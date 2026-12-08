import os
import re
import time
import logging
from collections import defaultdict, deque
from typing import Optional, List
import httpx
from fastapi import FastAPI, HTTPException, Query, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from services.market_service import yahoo_session, FEATURED_STOCKS
from services.funds_service import (
    fetch_bank_funds,
    get_banks_summary,
    evaluate_fund_institutional,
    compare_two_funds,
)
from services.wallstreet_engine import (
    WALLSTREET_MODULES,
    ACTIVE_MODELS_BY_PROVIDER,
    compute_dcf,
    compute_moat_scores,
    run_wallstreet_analysis,
    test_and_list_provider_models,
)
from services.copilot_service import run_copilot_chat, generate_monthly_prediction
from services.supabase_service import supabase_client

logger = logging.getLogger("aurea.security")

TICKER_RE = re.compile(r"^[A-Z0-9.\-^=]{1,20}$")
ALLOWED_RANGES = {"1mo", "3mo", "6mo", "1y", "2y", "5y"}
ALLOWED_INTERVALS = {"1d", "1wk", "1mo"}


def _validate_ticker(raw: str) -> str:
    tk = (raw or "").strip().upper()
    if not TICKER_RE.match(tk):
        raise HTTPException(status_code=400, detail="Formato de ticker inválido.")
    return tk


app = FastAPI(
    title="AUREA · Banca Chile & Wall Street Intelligence API",
    version="3.0.0",
    description="API hardened (OWASP Top 10 + Ley 21.719) para los 10 bancos/AGF de Chile y 9 marcos Wall Street con BYOK privado.",
    docs_url=None if os.getenv("VERCEL") else "/docs",
    redoc_url=None,
)

# Strict CORS allowlist (never wildcard '*' in production)
_default_origins = "https://santander-bice-invest.vercel.app"
if not os.getenv("VERCEL"):
    _default_origins += ",http://localhost:5173,http://127.0.0.1:5173"
_cors_origins = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", _default_origins).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-AI-Provider", "X-AI-Model", "X-AI-Key"],
)

# In-memory sliding-window rate limiter per client IP (defense-in-depth on warm serverless instances)
_RATE_BUCKETS: dict[str, deque] = defaultdict(deque)
_STRICT_PATHS = ("/api/ai/test", "/api/chat", "/api/analysis/run", "/api/predictions/generate")


@app.middleware("http")
async def security_headers_and_rate_limit(request: Request, call_next):
    path = request.url.path
    # Client IP extraction (Vercel X-Forwarded-For first hop)
    xff = request.headers.get("x-forwarded-for", "")
    client_ip = (xff.split(",")[0].strip() if xff else (request.client.host if request.client else "unknown"))

    # Sliding-window rate limit
    now = time.time()
    is_strict = any(path.startswith(p) for p in _STRICT_PATHS)
    limit = 30 if is_strict else 140
    bucket_key = f"{client_ip}:{'s' if is_strict else 'g'}"
    q = _RATE_BUCKETS[bucket_key]
    while q and now - q[0] > 60.0:
        q.popleft()
    if len(q) >= limit:
        logger.warning("[SECURITY] rate_limit_exceeded ip=%s path=%s", client_ip, path)
        return JSONResponse(
            status_code=429,
            content={"detail": "Demasiadas solicitudes. Espera unos segundos e intenta nuevamente."},
        )
    q.append(now)

    response = await call_next(request)
    # OWASP Mandatory Security Headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if is_strict or path.startswith("/api/cron"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    return response


class AnalysisRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=20)
    module_id: int = Field(ge=1, le=9)
    use_ai: bool = True
    wacc_pct: Optional[float] = Field(default=None, ge=3.0, le=30.0)
    growth_5y_pct: Optional[float] = Field(default=None, ge=-25.0, le=50.0)
    terminal_growth_pct: Optional[float] = Field(default=None, ge=0.0, le=8.0)
    prefetched_fundamentals: Optional[dict] = None
    prefetched_peers: Optional[List[dict]] = Field(default=None, max_length=10)

    @field_validator("ticker")
    @classmethod
    def check_ticker(cls, v: str) -> str:
        tk = v.strip().upper()
        if not TICKER_RE.match(tk):
            raise ValueError("Formato de ticker inválido")
        return tk


class DCFRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=20)
    wacc_pct: Optional[float] = Field(default=None, ge=3.0, le=30.0)
    growth_5y_pct: Optional[float] = Field(default=None, ge=-25.0, le=50.0)
    terminal_growth_pct: Optional[float] = Field(default=None, ge=0.0, le=8.0)

    @field_validator("ticker")
    @classmethod
    def check_ticker(cls, v: str) -> str:
        tk = v.strip().upper()
        if not TICKER_RE.match(tk):
            raise ValueError("Formato de ticker inválido")
        return tk


class FundEvalRequest(BaseModel):
    fund_id: str = Field(min_length=1, max_length=32)
    investment_clp: float = Field(default=10_000_000, ge=100_000, le=50_000_000_000)
    horizon_years: int = Field(default=5, ge=1, le=30)
    custom_tac_pct: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    expected_gross_return_pct: Optional[float] = Field(default=None, ge=-20.0, le=35.0)


class FundCompareRequest(BaseModel):
    fund_id_a: str = Field(min_length=1, max_length=32)
    fund_id_b: str = Field(min_length=1, max_length=32)
    investment_clp: float = Field(default=10_000_000, ge=100_000, le=50_000_000_000)
    horizon_years: int = Field(default=5, ge=1, le=30)
    tac_a: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    tac_b: Optional[float] = Field(default=None, ge=0.0, le=10.0)


class BatchQuotesRequest(BaseModel):
    tickers: List[str] = Field(max_length=30)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: List[dict] = Field(default=[], max_length=16)
    focused_ticker: Optional[str] = Field(default=None, max_length=20)
    portfolio: List[dict] = Field(default=[], max_length=40)


class PredictionRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=20)
    horizon_days: int = Field(default=30, ge=7, le=180)
    backtest_mode: bool = False

    @field_validator("ticker")
    @classmethod
    def check_ticker(cls, v: str) -> str:
        tk = v.strip().upper()
        if not TICKER_RE.match(tk):
            raise ValueError("Formato de ticker inválido")
        return tk


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "Aurea Capital · Banca Chile & Wall Street",
        "architecture": "stateless-byok+supabase-collective",
        "keyStorage": "client-browser-only",
        "security": {
            "owaspHeaders": True,
            "strictCors": True,
            "rateLimiting": True,
            "zeroBankCredentials": True,
            "ley21719PrivacyByDesign": True,
        },
        "supabaseConnected": supabase_client.enabled,
        "activeModels": ACTIVE_MODELS_BY_PROVIDER,
    }


@app.post("/api/ai/test")
def test_ai_connection(
    x_ai_provider: Optional[str] = Header(default="gemini"),
    x_ai_key: Optional[str] = Header(default=""),
):
    """Validates a user's BYOK key live and returns active models. Key is NEVER logged or stored."""
    try:
        return test_and_list_provider_models(x_ai_provider or "gemini", x_ai_key or "")
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        raise HTTPException(
            status_code=400,
            detail=f"La API rechazó la clave (HTTP {code}). Verifica que sea válida y tenga saldo o permisos activos.",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=400, detail="No se pudo verificar la clave en este momento. Intenta nuevamente.")


@app.get("/api/macro")
def get_macro():
    return yahoo_session.get_chile_macro()


@app.get("/api/overview")
def get_overview():
    from concurrent.futures import ThreadPoolExecutor

    bank_tickers = ["BSANTANDER.SN", "BICE.SN", "CHILE.SN", "BCI.SN", "ITAUCL.SN", "BSAC"]
    yahoo_session._ensure_crumb()

    def load_bank(tk: str):
        try:
            f = yahoo_session.get_fundamentals(tk)
            dcf = compute_dcf(f)
            moat = compute_moat_scores(f)
            return {
                "ticker": tk,
                "name": f["name"],
                "currency": f["currency"],
                "price": f["quote"]["price"],
                "changePct": f["quote"]["changePct"],
                "return1YPct": f["quote"]["periodReturn1YPct"],
                "marketCap": f["quote"]["marketCap"],
                "trailingPE": f["valuation"]["trailingPE"],
                "priceToBook": f["valuation"]["priceToBook"],
                "roePct": f["financialHealth"]["returnOnEquityPct"],
                "profitMarginsPct": f["financialHealth"]["profitMarginsPct"],
                "dividendYieldPct": f["quote"]["dividendYieldPct"],
                "moatScore": moat["overallScore"],
                "dcfVerdict": dcf["verdict"],
                "dcfUpsidePct": dcf["upsidePct"],
            }
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        fut_macro = pool.submit(yahoo_session.get_chile_macro)
        fut_funds = pool.submit(fetch_bank_funds)
        bank_futs = [pool.submit(load_bank, tk) for tk in bank_tickers]
        macro = fut_macro.result()
        funds = fut_funds.result()
        banks = [b for b in (bf.result() for bf in bank_futs) if b is not None]

    return {
        "macro": macro,
        "banks": banks,
        "fundsSummary": get_banks_summary(funds),
        "modules": [
            {"id": m["id"], "slug": m["slug"], "title": m["title"], "subtitle": m["subtitle"], "badge": m["badge"]}
            for m in WALLSTREET_MODULES
        ],
    }


@app.get("/api/stocks/featured")
def featured_stocks():
    return {"stocks": FEATURED_STOCKS}


@app.get("/api/stocks/search")
def search_stocks(q: str = Query(default="", max_length=60)):
    return {"results": yahoo_session.search_tickers(q)}


@app.post("/api/stocks/quotes")
def batch_quotes(req: BatchQuotesRequest):
    macro = yahoo_session.get_chile_macro()
    prices = {}
    valid_tickers = [t.strip().upper() for t in req.tickers if t and TICKER_RE.match(t.strip().upper())]
    for tk in set(valid_tickers[:30]):
        try:
            ch = yahoo_session.get_chart(tk, range_str="5d", interval="1d")
            prices[tk] = {"price": ch.get("price"), "currency": ch.get("currency"), "changePct": ch.get("changePct")}
        except Exception:
            prices[tk] = None
    return {"prices": prices, "usdCLP": float(macro.get("dolar", {}).get("valor") or 1034.97)}


@app.get("/api/stocks/{ticker}/chart")
def stock_chart(ticker: str, range: str = "1y", interval: str = "1wk"):
    tk = _validate_ticker(ticker)
    if range not in ALLOWED_RANGES:
        raise HTTPException(status_code=400, detail="Rango de gráfico no permitido.")
    if interval not in ALLOWED_INTERVALS:
        raise HTTPException(status_code=400, detail="Intervalo de gráfico no permitido.")
    try:
        return yahoo_session.get_chart(tk, range_str=range, interval=interval)
    except Exception:
        raise HTTPException(status_code=404, detail=f"No se pudo obtener gráfico para {tk}.")


@app.get("/api/stocks/{ticker}/profile")
def stock_profile(ticker: str):
    tk = _validate_ticker(ticker)
    try:
        fundamentals = yahoo_session.get_fundamentals(tk)
        peers = yahoo_session.get_peer_comparison(tk)
        dcf = compute_dcf(fundamentals)
        moat = compute_moat_scores(fundamentals)
        bk = "Santander" if "SANTANDER" in tk or tk == "BSAC" else ("BICE" if "BICE" in tk else ("IPSA" if tk.endswith(".SN") else "Global"))
        supabase_client.log_interest("stock_view", "stock", fundamentals["ticker"], fundamentals["name"], bk, fundamentals.get("sector", ""))
        return {
            "fundamentals": fundamentals,
            "peers": peers,
            "dcf": dcf,
            "moat": moat,
        }
    except Exception:
        raise HTTPException(status_code=404, detail=f"No se encontró información bursátil para {tk}.")


@app.post("/api/analysis/dcf")
def recalculate_dcf(req: DCFRequest):
    try:
        fundamentals = yahoo_session.get_fundamentals(req.ticker)
        return compute_dcf(
            fundamentals,
            wacc_pct=req.wacc_pct,
            growth_5y_pct=req.growth_5y_pct,
            terminal_growth_pct=req.terminal_growth_pct,
        )
    except Exception:
        raise HTTPException(status_code=400, detail=f"No se pudo recalcular FCD para {req.ticker}.")


@app.post("/api/analysis/run")
def run_analysis(
    req: AnalysisRequest,
    x_ai_provider: Optional[str] = Header(default="gemini"),
    x_ai_model: Optional[str] = Header(default=""),
    x_ai_key: Optional[str] = Header(default=""),
):
    try:
        fundamentals = req.prefetched_fundamentals or yahoo_session.get_fundamentals(req.ticker)
        peers = req.prefetched_peers if req.prefetched_peers is not None else yahoo_session.get_peer_comparison(req.ticker)
        dcf = compute_dcf(
            fundamentals,
            wacc_pct=req.wacc_pct,
            growth_5y_pct=req.growth_5y_pct,
            terminal_growth_pct=req.terminal_growth_pct,
        )
        moat = compute_moat_scores(fundamentals)
        macro = yahoo_session.get_chile_macro()
        return run_wallstreet_analysis(
            module_id=req.module_id,
            fundamentals=fundamentals,
            peers=peers,
            dcf=dcf,
            moat=moat,
            macro=macro,
            use_ai=req.use_ai,
            ai_provider=x_ai_provider or "gemini",
            ai_model=x_ai_model or "",
            ai_key=x_ai_key or "",
        )
    except Exception:
        raise HTTPException(status_code=400, detail=f"No se pudo ejecutar el marco {req.module_id} para {req.ticker}.")


@app.get("/api/funds")
def list_funds(
    bank: Optional[str] = Query(default=None, max_length=40),
    asset_class: Optional[str] = Query(default=None, max_length=60),
    q: Optional[str] = Query(default=None, max_length=80),
    refresh: bool = False,
):
    all_funds = fetch_bank_funds(force_refresh=refresh)
    funds = all_funds
    if bank and bank.lower() != "all":
        funds = [f for f in funds if f["bank"].lower() == bank.lower()]
    if asset_class and asset_class.lower() != "all":
        funds = [f for f in funds if f["assetClass"].lower() == asset_class.lower()]
    if q:
        ql = q.strip().lower()
        funds = [f for f in funds if ql in f["name"].lower() or ql in f["run"].lower() or ql in f["assetClass"].lower() or ql in f["bank"].lower()]

    categories = sorted({f["assetClass"] for f in all_funds})
    return {
        "total": len(funds),
        "summary": get_banks_summary(all_funds),
        "categories": categories,
        "funds": funds,
    }


@app.post("/api/funds/evaluate")
def evaluate_fund(req: FundEvalRequest):
    funds = fetch_bank_funds()
    fund = next((f for f in funds if f["id"] == req.fund_id or f["run"] == req.fund_id), None)
    if not fund:
        raise HTTPException(status_code=404, detail="Fondo no encontrado en el catálogo CMF.")
    macro = yahoo_session.get_chile_macro()
    supabase_client.log_interest("fund_eval", "fund", fund["run"], fund["name"], fund["bank"], fund["assetClass"])
    return evaluate_fund_institutional(
        fund=fund,
        macro=macro,
        investment_clp=req.investment_clp,
        horizon_years=req.horizon_years,
        custom_tac_pct=req.custom_tac_pct,
        expected_gross_return_pct=req.expected_gross_return_pct,
    )


@app.post("/api/funds/compare")
def compare_funds(req: FundCompareRequest):
    funds = fetch_bank_funds()
    fund_a = next((f for f in funds if f["id"] == req.fund_id_a or f["run"] == req.fund_id_a), None)
    fund_b = next((f for f in funds if f["id"] == req.fund_id_b or f["run"] == req.fund_id_b), None)
    if not fund_a or not fund_b:
        raise HTTPException(status_code=404, detail="Uno o ambos fondos no se encontraron en el catálogo CMF.")
    macro = yahoo_session.get_chile_macro()
    return compare_two_funds(
        fund_a=fund_a,
        fund_b=fund_b,
        macro=macro,
        investment_clp=req.investment_clp,
        horizon_years=req.horizon_years,
        tac_a=req.tac_a,
        tac_b=req.tac_b,
    )


@app.post("/api/chat")
def copilot_chat(
    req: ChatRequest,
    x_ai_provider: Optional[str] = Header(default="gemini"),
    x_ai_model: Optional[str] = Header(default=""),
    x_ai_key: Optional[str] = Header(default=""),
):
    if req.focused_ticker:
        _validate_ticker(req.focused_ticker)
    try:
        return run_copilot_chat(
            message=req.message,
            history=req.history,
            focused_ticker=req.focused_ticker,
            portfolio=req.portfolio,
            ai_provider=x_ai_provider or "gemini",
            ai_model=x_ai_model or "",
            ai_key=x_ai_key or "",
        )
    except Exception:
        raise HTTPException(status_code=400, detail="No se pudo procesar tu consulta en este momento.")


@app.post("/api/predictions/generate")
def create_prediction(
    req: PredictionRequest,
    x_ai_provider: Optional[str] = Header(default="gemini"),
    x_ai_model: Optional[str] = Header(default=""),
    x_ai_key: Optional[str] = Header(default=""),
):
    try:
        return generate_monthly_prediction(
            ticker=req.ticker,
            horizon_days=req.horizon_days,
            backtest_mode=req.backtest_mode,
            ai_provider=x_ai_provider or "gemini",
            ai_model=x_ai_model or "",
            ai_key=x_ai_key or "",
        )
    except Exception:
        raise HTTPException(status_code=400, detail=f"No se pudo generar la predicción para {req.ticker}.")


@app.get("/api/community/pulse")
def community_pulse():
    return supabase_client.get_community_pulse()


@app.api_route("/api/cron/verify-predictions", methods=["GET", "POST"])
def verify_due_predictions(authorization: Optional[str] = Header(default=None)):
    cron_secret = (os.environ.get("CRON_SECRET") or "").strip()
    if cron_secret and authorization != f"Bearer {cron_secret}":
        logger.warning("[SECURITY] unauthorized_cron_attempt")
        raise HTTPException(status_code=401, detail="No autorizado.")

    if not supabase_client.enabled:
        return {"connected": False, "verified": 0, "message": "Supabase no configurado aún"}

    due = supabase_client.list_open_due_predictions(include_all_open=False)
    verified_count = 0
    price_cache = {}
    for row in due:
        tk = row["ticker"]
        if tk not in price_cache:
            try:
                ch = yahoo_session.get_chart(tk, range_str="5d", interval="1d")
                price_cache[tk] = ch.get("price")
            except Exception:
                price_cache[tk] = None
        cur_p = price_cache[tk]
        if cur_p is None or not row.get("start_price"):
            continue

        start_p = float(row["start_price"])
        target_p = float(row["target_price"])
        act_ret = ((cur_p - start_p) / start_p) * 100.0
        act_dir = "ALCISTA" if act_ret >= 1.0 else ("BAJISTA" if act_ret <= -1.0 else "NEUTRAL")
        direction = row["direction"]
        dir_hit = (direction == act_dir) or (direction == "ALCISTA" and act_ret > 0) or (direction == "BAJISTA" and act_ret < 0)
        r_low = row.get("range_low")
        r_high = row.get("range_high")
        in_band = bool(r_low is not None and r_high is not None and float(r_low) <= cur_p <= float(r_high))
        mape = abs((cur_p - target_p) / cur_p) * 100.0 if cur_p > 0 else 0.0

        if supabase_client.mark_prediction_verified(row["id"], float(cur_p), act_ret, dir_hit, in_band, mape):
            verified_count += 1

    return {"connected": True, "checked": len(due), "verified": verified_count}

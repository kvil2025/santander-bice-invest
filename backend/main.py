from typing import Optional, List
import httpx
from fastapi import FastAPI, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from services.market_service import yahoo_session, FEATURED_STOCKS
from services.funds_service import fetch_bank_funds, evaluate_fund_institutional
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

app = FastAPI(
    title="AUREA · Santander & BICE Intelligence API",
    version="2.0.0",
    description="API stateless estilo Wall Street (9 frameworks) + Fondos Mutuos Santander & BICE con BYOK privado.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalysisRequest(BaseModel):
    ticker: str
    module_id: int = Field(ge=1, le=9)
    use_ai: bool = True
    wacc_pct: Optional[float] = None
    growth_5y_pct: Optional[float] = None
    terminal_growth_pct: Optional[float] = None
    prefetched_fundamentals: Optional[dict] = None
    prefetched_peers: Optional[List[dict]] = None


class DCFRequest(BaseModel):
    ticker: str
    wacc_pct: Optional[float] = None
    growth_5y_pct: Optional[float] = None
    terminal_growth_pct: Optional[float] = None


class FundEvalRequest(BaseModel):
    fund_id: str
    investment_clp: float = 10_000_000
    horizon_years: int = 5
    custom_tac_pct: Optional[float] = None
    expected_gross_return_pct: Optional[float] = None


class BatchQuotesRequest(BaseModel):
    tickers: List[str]


class ChatRequest(BaseModel):
    message: str
    history: List[dict] = []
    focused_ticker: Optional[str] = None
    portfolio: List[dict] = []


class PredictionRequest(BaseModel):
    ticker: str
    horizon_days: int = Field(default=30, ge=7, le=180)
    backtest_mode: bool = False


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "Aurea Capital · Santander & BICE",
        "architecture": "stateless-byok+supabase-collective",
        "keyStorage": "client-browser-only",
        "supabaseConnected": supabase_client.enabled,
        "activeModels": ACTIVE_MODELS_BY_PROVIDER,
    }


@app.post("/api/ai/test")
def test_ai_connection(
    x_ai_provider: Optional[str] = Header(default="gemini"),
    x_ai_key: Optional[str] = Header(default=""),
):
    """Validates a user's BYOK key against Gemini/Claude/OpenAI and returns live models accessible to that key."""
    try:
        return test_and_list_provider_models(x_ai_provider or "gemini", x_ai_key or "")
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        detail = f"La API rechazó la clave (HTTP {code}). Verifica que sea válida y tenga saldo/permisos."
        raise HTTPException(status_code=400, detail=detail)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"No se pudo verificar la clave: {exc}")


@app.get("/api/macro")
def get_macro():
    return yahoo_session.get_chile_macro()


@app.get("/api/overview")
def get_overview():
    from concurrent.futures import ThreadPoolExecutor

    bank_tickers = ["BSANTANDER.SN", "BICE.SN", "CHILE.SN", "BCI.SN", "BSAC"]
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

    with ThreadPoolExecutor(max_workers=7) as pool:
        fut_macro = pool.submit(yahoo_session.get_chile_macro)
        fut_funds = pool.submit(fetch_bank_funds)
        bank_futs = [pool.submit(load_bank, tk) for tk in bank_tickers]
        macro = fut_macro.result()
        funds = fut_funds.result()
        banks = [b for b in (bf.result() for bf in bank_futs) if b is not None]

    sant_count = sum(1 for x in funds if x["bank"] == "Santander")
    bice_count = sum(1 for x in funds if x["bank"] == "BICE")

    return {
        "macro": macro,
        "banks": banks,
        "fundsSummary": {
            "total": len(funds),
            "santander": sant_count,
            "bice": bice_count,
        },
        "modules": [
            {"id": m["id"], "slug": m["slug"], "title": m["title"], "subtitle": m["subtitle"], "badge": m["badge"]}
            for m in WALLSTREET_MODULES
        ],
    }


@app.get("/api/stocks/featured")
def featured_stocks():
    return {"stocks": FEATURED_STOCKS}


@app.get("/api/stocks/search")
def search_stocks(q: str = Query(default="")):
    return {"results": yahoo_session.search_tickers(q)}


@app.post("/api/stocks/quotes")
def batch_quotes(req: BatchQuotesRequest):
    """Hydrates live prices for a user's browser-local portfolio."""
    macro = yahoo_session.get_chile_macro()
    prices = {}
    for tk in set(t.strip().upper() for t in req.tickers if t.strip()):
        try:
            ch = yahoo_session.get_chart(tk, range_str="5d", interval="1d")
            prices[tk] = {"price": ch.get("price"), "currency": ch.get("currency"), "changePct": ch.get("changePct")}
        except Exception:
            prices[tk] = None
    return {"prices": prices, "usdCLP": float(macro.get("dolar", {}).get("valor") or 1034.97)}


@app.get("/api/stocks/{ticker}/chart")
def stock_chart(ticker: str, range: str = "1y", interval: str = "1wk"):
    try:
        return yahoo_session.get_chart(ticker, range_str=range, interval=interval)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"No se pudo obtener gráfico para {ticker}: {exc}")


@app.get("/api/stocks/{ticker}/profile")
def stock_profile(ticker: str):
    try:
        fundamentals = yahoo_session.get_fundamentals(ticker)
        peers = yahoo_session.get_peer_comparison(ticker)
        dcf = compute_dcf(fundamentals)
        moat = compute_moat_scores(fundamentals)
        bk = "Santander" if "SANTANDER" in ticker.upper() or ticker.upper() == "BSAC" else ("BICE" if "BICE" in ticker.upper() else ("IPSA" if ticker.upper().endswith(".SN") else "Global"))
        supabase_client.log_interest("stock_view", "stock", fundamentals["ticker"], fundamentals["name"], bk, fundamentals.get("sector", ""))
        return {
            "fundamentals": fundamentals,
            "peers": peers,
            "dcf": dcf,
            "moat": moat,
        }
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"No se pudo cargar perfil de {ticker}: {exc}")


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
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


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
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error ejecutando análisis: {exc}")


@app.get("/api/funds")
def list_funds(
    bank: Optional[str] = None,
    asset_class: Optional[str] = None,
    q: Optional[str] = None,
    refresh: bool = False,
):
    funds = fetch_bank_funds(force_refresh=refresh)
    if bank and bank.lower() != "all":
        funds = [f for f in funds if f["bank"].lower() == bank.lower()]
    if asset_class and asset_class.lower() != "all":
        funds = [f for f in funds if f["assetClass"].lower() == asset_class.lower()]
    if q:
        ql = q.strip().lower()
        funds = [f for f in funds if ql in f["name"].lower() or ql in f["run"].lower() or ql in f["assetClass"].lower()]

    all_funds = fetch_bank_funds(force_refresh=False)
    categories = sorted({f["assetClass"] for f in all_funds})
    return {
        "total": len(funds),
        "categories": categories,
        "funds": funds,
    }


@app.post("/api/funds/evaluate")
def evaluate_fund(req: FundEvalRequest):
    funds = fetch_bank_funds()
    fund = next((f for f in funds if f["id"] == req.fund_id or f["run"] == req.fund_id), None)
    if not fund:
        raise HTTPException(status_code=404, detail="Fondo no encontrado en catálogo Santander/BICE")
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


@app.post("/api/chat")
def copilot_chat(
    req: ChatRequest,
    x_ai_provider: Optional[str] = Header(default="gemini"),
    x_ai_model: Optional[str] = Header(default=""),
    x_ai_key: Optional[str] = Header(default=""),
):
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
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error en Consultor IA: {exc}")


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
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error generando predicción: {exc}")


@app.get("/api/community/pulse")
def community_pulse():
    """Returns anonymized collective intelligence: AI model accuracy ranking, trending stocks/funds, and calibration memory."""
    return supabase_client.get_community_pulse()


@app.api_route("/api/cron/verify-predictions", methods=["GET", "POST"])
def verify_due_predictions(authorization: Optional[str] = Header(default=None)):
    """Daily Vercel Cron (or manual audit) that verifies all due predictions in Supabase against live Yahoo prices."""
    import os
    cron_secret = (os.environ.get("CRON_SECRET") or "").strip()
    if cron_secret and authorization != f"Bearer {cron_secret}":
        raise HTTPException(status_code=401, detail="Unauthorized cron call")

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

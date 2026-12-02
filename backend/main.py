from typing import Optional, List
from fastapi import FastAPI, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from services.market_service import yahoo_session, FEATURED_STOCKS
from services.funds_service import fetch_bank_funds, evaluate_fund_institutional
from services.wallstreet_engine import (
    WALLSTREET_MODULES,
    compute_dcf,
    compute_moat_scores,
    run_wallstreet_analysis,
)
from services.copilot_service import run_copilot_chat, generate_monthly_prediction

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
        "architecture": "stateless-byok",
        "keyStorage": "client-browser-only",
    }


@app.get("/api/macro")
def get_macro():
    return yahoo_session.get_chile_macro()


@app.get("/api/overview")
def get_overview():
    macro = yahoo_session.get_chile_macro()
    bank_tickers = ["BSANTANDER.SN", "BICE.SN", "CHILE.SN", "BCI.SN", "BSAC"]
    banks = []
    for tk in bank_tickers:
        try:
            f = yahoo_session.get_fundamentals(tk)
            dcf = compute_dcf(f)
            moat = compute_moat_scores(f)
            banks.append({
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
            })
        except Exception:
            continue

    funds = fetch_bank_funds()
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
        fundamentals = yahoo_session.get_fundamentals(req.ticker)
        peers = yahoo_session.get_peer_comparison(req.ticker)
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

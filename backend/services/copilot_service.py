import re
import json
import math
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from .market_service import yahoo_session, FEATURED_STOCKS
from .funds_service import fetch_bank_funds
from .wallstreet_engine import compute_dcf, compute_moat_scores, _call_provider_ai
from .supabase_service import supabase_client

# Detect tickers mentioned in a user's free-form question
KNOWN_ALIASES = {
    "santander": "BSANTANDER.SN",
    "bsantander": "BSANTANDER.SN",
    "bice": "BICE.SN",
    "bicecorp": "BICE.SN",
    "banco de chile": "CHILE.SN",
    "bci": "BCI.SN",
    "itau": "ITAUCL.SN",
    "sqm": "SQM-B.SN",
    "copec": "COPEC.SN",
    "falabella": "FALABELLA.SN",
    "cencosud": "CENCOSUD.SN",
    "latam": "LTM.SN",
    "cmpc": "CMPC.SN",
    "enel": "ENELAM.SN",
    "parque arauco": "PARAUCO.SN",
    "nvidia": "NVDA",
    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "mercadolibre": "MELI",
    "s&p": "SPY",
}


STOP_TOKENS = {
    "USD", "CLP", "EUR", "UF", "TPM", "ROE", "ROA", "PER", "FCD", "DCF", "CMF",
    "TAC", "APV", "ETF", "IA", "AI", "API", "PDF", "PC", "EPS", "IPSA", "BICE",
    "BCI", "SQM", "CMPC", "COPEC", "CHILE", "BANCO", "AFP", "LIR", "BCCH", "RUN",
    "AGF", "HOLD", "BUY", "SELL", "YTD", "TTM", "NIM", "CET1", "WACC", "CAGR",
    "TAM", "SAM", "IPO", "ESG", "GDP", "PIB", "IPC", "UTM", "SII", "MOP", "USD",
    "EBITDA", "FFMM", "USA", "EEUU", "LATAM", "NYSE", "NASDAQ", "CBOE", "HOY",
    "MES", "ANO", "ANOS", "DIA", "DIAS", "VER", "QUE", "POR", "CON", "SIN", "DEL",
    "LAS", "LOS", "UNA", "UNO", "MAS", "PERO", "COMO", "CUAL",
}


def extract_relevant_tickers(
    message: str,
    focused_ticker: Optional[str] = None,
    portfolio: Optional[List[Dict[str, Any]]] = None,
) -> List[str]:
    found: List[str] = []
    if focused_ticker:
        found.append(focused_ticker.strip().upper())

    low = message.lower()
    # If user asks about their portfolio, pull their stock tickers first
    if portfolio and any(k in low for k in ["portafolio", "cartera", "mis acciones", "mis posiciones", "mis inversiones"]):
        for item in portfolio:
            if item.get("asset_type") == "accion" and item.get("symbol_or_run"):
                tk = str(item["symbol_or_run"]).strip().upper()
                if tk and tk not in found:
                    found.append(tk)

    for alias, tk in KNOWN_ALIASES.items():
        if alias in low and tk not in found:
            found.append(tk)

    # Explicit ticker tokens like BSANTANDER.SN, NVDA, SQM-B.SN
    for m in re.findall(r"\b([A-Z]{2,12}(?:-[A-Z])?\.SN|[A-Z]{2,5})\b", message):
        if m in STOP_TOKENS:
            continue
        # Skip plain prefix if <m>.SN is already included (e.g. BICE vs BICE.SN)
        if f"{m}.SN" in found:
            continue
        if m not in found:
            found.append(m)

    if not found:
        found = ["BSANTANDER.SN", "BICE.SN"]
    return found[:4]


def find_matching_funds(message: str, limit: int = 10) -> List[Dict[str, Any]]:
    funds = fetch_bank_funds()
    low = message.lower()

    bank_aliases = {
        "Santander": ["santander"],
        "BICE": ["bice"],
        "Banco de Chile": ["banco de chile", "banchile"],
        "BCI": ["bci"],
        "Itaú": ["itau", "itaú"],
        "Scotiabank": ["scotia", "scotiabank"],
        "BancoEstado": ["bancoestado", "banco estado"],
        "Security": ["security"],
        "LarrainVial": ["larrainvial", "larrain vial"],
        "Fintual": ["fintual"],
    }
    matched_banks = [bk for bk, kws in bank_aliases.items() if any(k in low for k in kws)]
    pool = [f for f in funds if f["bank"] in matched_banks] if matched_banks else funds

    keywords = [
        w for w in re.findall(r"[a-záéíóúñ0-9]{3,}", low)
        if w not in ("como", "para", "sobre", "cual", "cuales", "donde", "quiero", "saber", "mejor", "mejores", "fondo", "fondos", "mutuo", "mutuos", "banco", "bancos", "accion", "acciones")
    ]
    scored = []
    for f in pool:
        hay = f"{f['name']} {f['assetClass']} {f['run']} {f['currency']} {f['bank']}".lower()
        score = sum(2 if kw in hay else 0 for kw in keywords)
        if score > 0:
            scored.append((score, f))
    scored.sort(key=lambda x: x[0], reverse=True)
    if scored:
        return [x[1] for x in scored[:limit]]

    # Balanced multi-bank sample
    out = []
    for bk in (matched_banks or ["Santander", "BICE", "Banco de Chile", "BCI", "Itaú"]):
        out.extend([f for f in funds if f["bank"] == bk][:2])
    return out[:limit]


def run_copilot_chat(
    message: str,
    history: List[Dict[str, str]],
    focused_ticker: Optional[str],
    portfolio: List[Dict[str, Any]],
    ai_provider: str,
    ai_model: str,
    ai_key: str,
) -> Dict[str, Any]:
    macro = yahoo_session.get_chile_macro()
    tickers = extract_relevant_tickers(message, focused_ticker, portfolio)
    stocks_ctx = []
    for tk in tickers:
        try:
            f = yahoo_session.get_fundamentals(tk)
            if f["quote"].get("price") is None:
                continue
            dcf = compute_dcf(f)
            moat = compute_moat_scores(f)
            stocks_ctx.append({
                "ticker": tk,
                "name": f["name"],
                "currency": f["currency"],
                "price": f["quote"]["price"],
                "changePct": f["quote"]["changePct"],
                "return1YPct": f["quote"]["periodReturn1YPct"],
                "trailingPE": f["valuation"]["trailingPE"],
                "priceToBook": f["valuation"]["priceToBook"],
                "roePct": f["financialHealth"]["returnOnEquityPct"],
                "profitMarginsPct": f["financialHealth"]["profitMarginsPct"],
                "dividendYieldPct": f["quote"]["dividendYieldPct"],
                "moatScore": moat["overallScore"],
                "dcfIntrinsic": dcf.get("intrinsicValue"),
                "dcfVerdict": dcf.get("verdict"),
                "dcfUpsidePct": dcf.get("upsidePct"),
            })
        except Exception:
            continue

    funds_ctx = []
    if any(k in message.lower() for k in ["fondo", "mutuo", "ffmm", "tac", "money market", "renta fija", "balanceado", "run", "bice", "santander", "invertir", "ahorro"]):
        funds_ctx = [
            {
                "bank": x["bank"],
                "name": x["name"],
                "run": x["run"],
                "assetClass": x["assetClass"],
                "currency": x["currency"],
                "riskLevel": x["riskLevel"],
                "typicalTacRange": f"{x['typicalTacMin']}%-{x['typicalTacMax']}%",
                "liquidity": x["liquidity"],
            }
            for x in find_matching_funds(message, limit=10)
        ]

    context_payload = {
        "chileMacroLive": {
            "uf": macro.get("uf", {}).get("valor"),
            "usdCLP": macro.get("dolar", {}).get("valor"),
            "tpmPct": macro.get("tpm", {}).get("valor"),
        },
        "stocksLive": stocks_ctx,
        "matchingFundsCMF": funds_ctx,
        "userPortfolioLocal": portfolio[:15] if portfolio else [],
    }

    # Log anonymized collective interest (zero PII)
    for s in stocks_ctx[:2]:
        bk = "Santander" if "SANTANDER" in s["ticker"] or s["ticker"] == "BSAC" else ("BICE" if "BICE" in s["ticker"] else ("IPSA" if s["ticker"].endswith(".SN") else "Global"))
        supabase_client.log_interest("chat_query", "stock", s["ticker"], s["name"], bk, "Consultor IA")
    for fd in funds_ctx[:2]:
        supabase_client.log_interest("chat_query", "fund", fd["run"], fd["name"], fd["bank"], fd["assetClass"])

    # If user has connected their BYOK AI key -> full conversational Wall Street advisor!
    api_key = (ai_key or "").strip()
    if api_key:
        conv_lines = []
        for turn in (history or [])[-8:]:
            role = "Usuario" if turn.get("role") == "user" else "Consultor Aurea"
            conv_lines.append(f"{role}: {turn.get('content', '')}")
        conv_block = "\n".join(conv_lines)

        prompt = (
            "Eres el Consultor Financiero Sénior de Aurea Capital, especialista en mercado chileno (Banco Santander-Chile, Banco BICE, "
            "Santander Asset Management, BICE Inversiones, Fondos Mutuos CMF, IPSA) y acciones de Wall Street.\n"
            "Responde en español claro, directo, elegante y profesional con Markdown (tablas/viñetas cuando ayuden). "
            "Usa OBLIGATORIAMENTE los datos reales en vivo entregados abajo y NO inventes precios ni cifras distintas.\n"
            "Si el usuario pregunta por fondos mutuos, considera comisiones TAC, series (clásica vs digital/APV), liquidez y contexto UF/TPM.\n"
            "Incluye una breve nota al final cuando corresponda recordando que es análisis informativo.\n\n"
            f"DATOS EN VIVO DISPONIBLES:\n```json\n{json.dumps(context_payload, ensure_ascii=False)}\n```\n\n"
            f"HISTORIAL RECIENTE:\n{conv_block}\n\n"
            f"PREGUNTA ACTUAL DEL USUARIO:\n{message}"
        )
        provider_labels = {"gemini": "Google Gemini", "claude": "Anthropic Claude", "openai": "OpenAI"}
        try:
            reply = _call_provider_ai(ai_provider, ai_model, api_key, prompt)
            return {
                "reply": reply,
                "mode": ai_provider,
                "modelUsed": f"{provider_labels.get(ai_provider, ai_provider)} ({ai_model or 'auto'}) · BYOK Local",
                "contextUsed": {"tickers": [s["ticker"] for s in stocks_ctx], "fundsCount": len(funds_ctx)},
            }
        except Exception as exc:
            # Graceful fallback with live data summary + clear error hint
            fallback = _build_quant_chat_reply(message, stocks_ctx, funds_ctx, macro, portfolio)
            return {
                "reply": f"_Aviso: No se pudo conectar con {provider_labels.get(ai_provider, ai_provider)} (revisa tu API Key o cuota). Aquí tienes el resumen con datos en vivo:_\n\n{fallback}",
                "mode": "quant",
                "modelUsed": "Motor Cuantitativo en Vivo (Fallback)",
                "error": str(exc),
                "contextUsed": {"tickers": [s["ticker"] for s in stocks_ctx], "fundsCount": len(funds_ctx)},
            }

    # No API key connected -> still answer usefully with live data!
    return {
        "reply": _build_quant_chat_reply(message, stocks_ctx, funds_ctx, macro, portfolio),
        "mode": "quant",
        "modelUsed": "Motor de Datos en Vivo (Conecta Gemini / Claude / OpenAI para conversación libre avanzada)",
        "contextUsed": {"tickers": [s["ticker"] for s in stocks_ctx], "fundsCount": len(funds_ctx)},
    }


def _build_quant_chat_reply(
    message: str,
    stocks: List[Dict[str, Any]],
    funds: List[Dict[str, Any]],
    macro: Dict[str, Any],
    portfolio: Optional[List[Dict[str, Any]]] = None,
) -> str:
    lines = ["### Respuesta con Datos en Vivo"]
    uf_v = macro.get("uf", {}).get("valor")
    usd_v = macro.get("dolar", {}).get("valor")
    tpm_v = macro.get("tpm", {}).get("valor")
    lines.append(
        f"**Macro Chile hoy:** UF `${uf_v:,.2f}` · USD/CLP `${usd_v:,.2f}` · TPM `{tpm_v}%`."
        if (uf_v and usd_v)
        else f"**Macro Chile hoy:** UF `{uf_v or 'N/D'}` · USD/CLP `{usd_v or 'N/D'}` · TPM `{tpm_v or 'N/D'}%`."
    )

    if portfolio and any(k in message.lower() for k in ["portafolio", "cartera", "posiciones", "mis acciones", "mis inversiones"]):
        lines.append("\n#### Diagnóstico Rápido de tu Portafolio Registrado")
        by_bank: Dict[str, int] = {}
        for item in portfolio:
            bk = item.get("bank") or "Otro"
            by_bank[bk] = by_bank.get(bk, 0) + 1
            lines.append(
                f"- **{item.get('name', item.get('symbol_or_run'))}** (`{item.get('bank')}` · `{item.get('symbol_or_run')}`) — Cant.: `{item.get('quantity')}` · Costo: `{item.get('avg_cost')} {item.get('currency', 'CLP')}`"
            )
        conc = ", ".join(f"{k}: {v} pos." for k, v in by_bank.items())
        lines.append(f"- **Distribución por banco:** {conc}. *Revisa concentración por emisor y comisiones TAC si mantienes fondos mutuos retail.*")
    elif any(k in message.lower() for k in ["portafolio", "cartera"]) and not portfolio:
        lines.append("\n_Aún no tienes posiciones guardadas en la pestaña **Portafolio**. Agrega tus acciones o fondos de Santander/BICE ahí para evaluarlos automáticamente aquí._")

    if stocks:
        lines.append("\n#### Acciones Relevantes Detectadas")
        lines.append("| Ticker | Precio | 12M | P/E | ROE | Foso | Veredicto FCD |")
        lines.append("| :--- | ---: | ---: | ---: | ---: | :---: | :--- |")
        for s in stocks:
            price_str = f"{s['price']:,.2f} {s['currency']}" if s.get("price") is not None else "N/D"
            pe = f"{s['trailingPE']:.2f}x" if s.get("trailingPE") else "N/D"
            roe = f"{s['roePct']:.2f}%" if s.get("roePct") is not None else "N/D"
            r1y = f"{s['return1YPct']:+.2f}%" if s.get("return1YPct") is not None else "N/D"
            up = f" ({s['dcfUpsidePct']:+.1f}%)" if s.get("dcfUpsidePct") is not None else ""
            lines.append(
                f"| **{s['ticker']}** | {price_str} | {r1y} | {pe} | {roe} | {s['moatScore']}/10 | {s.get('dcfVerdict') or 'N/D'}{up} |"
            )
    if funds:
        lines.append("\n#### Fondos Mutuos CMF Relacionados (Santander / BICE)")
        for fd in funds[:6]:
            lines.append(
                f"- **{fd['name']}** (`{fd['bank']}` · RUN `{fd['run']}`) — {fd['assetClass']} · Moneda `{fd['currency']}` · Riesgo `{fd['riskLevel']}/7` · TAC ref. `{fd['typicalTacRange']}`"
            )
    lines.append(
        "\n**Tip:** Conecta tu clave personal de **Gemini, Claude u OpenAI** en el botón `Conectar IA` arriba a la derecha (se guarda solo en tu navegador) para mantener conversaciones libres profundas sobre cualquier tesis, fondo o estrategia."
    )
    return "\n".join(lines)


def generate_monthly_prediction(
    ticker: str,
    horizon_days: int = 30,
    backtest_mode: bool = False,
    ai_provider: str = "gemini",
    ai_model: str = "",
    ai_key: str = "",
) -> Dict[str, Any]:
    """
    Generates a structured 30-day stock prediction with clear target price, direction, confidence band,
    and thesis so accuracy can be verified objectively later.
    If backtest_mode=True, anchors the prediction 30 days ago using real historical data so the user can
    immediately test the accuracy verification engine!
    """
    ticker = ticker.strip().upper()
    f = yahoo_session.get_fundamentals(ticker)
    dcf = compute_dcf(f)
    moat = compute_moat_scores(f)
    ch_6m = yahoo_session.get_chart(ticker, range_str="6mo", interval="1d")
    series = ch_6m.get("series") or []

    now_dt = datetime.utcnow()
    if backtest_mode and len(series) >= 35:
        anchor_pt = series[-22]  # ~1 trading month ago
        start_price = float(anchor_pt["close"])
        created_date = anchor_pt["date"]
        target_date = series[-1]["date"]
        recent_slice = series[:-21]
    else:
        start_price = float(f["quote"]["price"] or (series[-1]["close"] if series else 0))
        created_date = now_dt.strftime("%Y-%m-%d")
        target_date = (now_dt + timedelta(days=horizon_days)).strftime("%Y-%m-%d")
        recent_slice = series

    if start_price <= 0:
        raise ValueError(f"Sin precio válido para {ticker}")

    # Quantitative signals strictly scaled to horizon_days (and zero look-ahead bias in backtest mode!)
    horizon_scale = max(horizon_days / 30.0, 0.25)
    closes = [p["close"] for p in recent_slice if p.get("close")]
    mom_20d = ((closes[-1] - closes[-20]) / closes[-20]) * 100.0 if len(closes) >= 21 and closes[-20] > 0 else 0.0
    mom_60d = ((closes[-1] - closes[-60]) / closes[-60]) * 100.0 if len(closes) >= 61 and closes[-60] > 0 else mom_20d

    # Compute realized volatility strictly from recent_slice (no future leakage in backtest!)
    if len(closes) >= 15:
        log_rets = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes)) if closes[i - 1] > 0]
        mean_lr = sum(log_rets) / len(log_rets)
        var_lr = sum((x - mean_lr) ** 2 for x in log_rets) / max(len(log_rets) - 1, 1)
        vol_ann = max(min(math.sqrt(var_lr * 252.0) * 100.0, 95.0), 8.0)
    else:
        vol_ann = float(f["quote"].get("volatilityPct") or 22.0)

    sigma_horizon = vol_ann * math.sqrt(horizon_days / 365.0)
    dcf_upside = float(dcf.get("upsidePct") or 0.0)
    roe = float(f["financialHealth"].get("returnOnEquityPct") or 12.0)

    if backtest_mode:
        # Strict point-in-time historical signal (momentum + trend continuation only; zero future DCF/ROE leakage!)
        monthly_signal = max(min((mom_20d * 0.30 + mom_60d * 0.15), 8.0), -8.0)
        raw_expected = monthly_signal * min(horizon_scale, 3.0)
    else:
        horizon_dcf_pull = max(min(dcf_upside * (horizon_days / 365.0), 12.0), -12.0)
        horizon_mom_signal = max(min((mom_20d * 0.25 + mom_60d * 0.10) * math.sqrt(horizon_scale), 8.0), -8.0)
        quality_drift = (0.6 if roe >= 15 else (0.2 if roe >= 8 else -0.4)) * horizon_scale
        raw_expected = horizon_dcf_pull + horizon_mom_signal + quality_drift

    # Self-feeding calibration memory from Supabase collective history
    calibration = None if backtest_mode else supabase_client.get_ticker_calibration(ticker)
    cal_note = ""
    bias_adjustment = 0.0
    if calibration and (calibration.get("verified_count") or 0) >= 2:
        hit_r = calibration.get("hit_rate_pct")
        bias = float(calibration.get("avg_bias_pct") or 0.0)
        vc = calibration.get("verified_count")
        bias_adjustment = max(min(-0.35 * bias, 2.5), -2.5)
        cal_note = f" Calibración colectiva ({vc} auditorías previas: asertividad {hit_r}%, sesgo {bias:+.1f}% → ajuste {bias_adjustment:+.2f}%)."

    cap_ret = min(12.0 * math.sqrt(horizon_scale), 35.0)
    expected_ret_pct = round(max(min(raw_expected + bias_adjustment, cap_ret), -cap_ret), 2)
    dir_thresh = round(1.2 * math.sqrt(horizon_scale), 2)
    direction = "ALCISTA" if expected_ret_pct >= dir_thresh else ("BAJISTA" if expected_ret_pct <= -dir_thresh else "NEUTRAL")
    target_price = round(start_price * (1.0 + expected_ret_pct / 100.0), 2)
    range_low = round(max(start_price * (1.0 + (expected_ret_pct - sigma_horizon * 0.85) / 100.0), 0.01), 2)
    range_high = round(start_price * (1.0 + (expected_ret_pct + sigma_horizon * 0.85) / 100.0), 2)
    confidence_pct = int(max(min(round(78 - sigma_horizon * 1.1), 85), 45))

    if backtest_mode:
        thesis = (
            f"Backtest estricto sin fuga futura ({created_date} → {target_date}): señal histórica basada solo en momentum previo "
            f"20D ({mom_20d:+.1f}%) / 60D ({mom_60d:+.1f}%) y volatilidad realizada de ±{sigma_horizon:.1f}%."
        )
    else:
        thesis = (
            f"Señal cuantitativa {horizon_days}D basada en momentum 20D ({mom_20d:+.1f}%), convergencia FCD ({dcf.get('verdict')} {dcf_upside:+.1f}%), "
            f"ROE de {roe:.1f}% y volatilidad estimada de ±{sigma_horizon:.1f}%.{cal_note}"
        )
    engine_label = "Motor Cuantitativo"
    used_provider = "quant"

    # If user connected BYOK AI (and not pure historical backtest), inject collective calibration memory!
    api_key = (ai_key or "").strip()
    if api_key and not backtest_mode:
        cal_prompt_block = (
            f"\nMEMORIA DE CALIBRACIÓN COLECTIVA ({ticker}): {cal_note}\nAjusta tu sesgo si históricamente el modelo sobreestimó o subestimó."
            if cal_note
            else ""
        )
        ai_prompt = (
            f"Actúa como analista cuantitativo y estratega de Wall Street. Genera una PREDICCIÓN ({horizon_days} días) "
            f"para {f['name']} ({ticker}) cuyo precio actual es {start_price} {f['currency']}.\n"
            f"Datos reales: Retorno 12M={f['quote'].get('periodReturn1YPct')}%, Momentum 20D={mom_20d:.2f}%, "
            f"P/E={f['valuation'].get('trailingPE')}, P/B={f['valuation'].get('priceToBook')}, ROE={roe}%, "
            f"FCD={dcf.get('verdict')} ({dcf_upside}%), Foso={moat['overallScore']}/10, Volatilidad {horizon_days}D ±{sigma_horizon:.1f}%.{cal_prompt_block}\n\n"
            "Responde EXCLUSIVAMENTE con un JSON válido (sin texto adicional) con estas claves exactas:\n"
            '{"direction": "ALCISTA"|"NEUTRAL"|"BAJISTA", "expectedReturnPct": numero, "confidencePct": entero_50_a_90, "thesis": "2 frases concretas en español con el catalizador principal"}'
        )
        try:
            raw_ai = _call_provider_ai(ai_provider, ai_model, api_key, ai_prompt)
            m_json = re.search(r"\{.*\}", raw_ai, re.S)
            if m_json:
                parsed = json.loads(m_json.group(0))
                ai_dir = str(parsed.get("direction", direction)).upper()
                if ai_dir in ("ALCISTA", "NEUTRAL", "BAJISTA"):
                    direction = ai_dir
                if parsed.get("expectedReturnPct") is not None:
                    expected_ret_pct = round(max(min(float(parsed["expectedReturnPct"]), cap_ret), -cap_ret), 2)
                    target_price = round(start_price * (1.0 + expected_ret_pct / 100.0), 2)
                    range_low = round(max(start_price * (1.0 + (expected_ret_pct - sigma_horizon * 0.85) / 100.0), 0.01), 2)
                    range_high = round(start_price * (1.0 + (expected_ret_pct + sigma_horizon * 0.85) / 100.0), 2)
                if parsed.get("confidencePct") is not None:
                    confidence_pct = int(max(min(int(parsed["confidencePct"]), 95), 40))
                if parsed.get("thesis"):
                    thesis = str(parsed["thesis"]).strip()
                prov_name = {"gemini": "Gemini", "claude": "Claude", "openai": "OpenAI"}.get(ai_provider, ai_provider)
                engine_label = f"{prov_name} ({ai_model or 'auto'})"
                used_provider = ai_provider
        except Exception:
            pass

    result = {
        "id": f"{ticker}-{int(now_dt.timestamp() * 1000)}",
        "ticker": ticker,
        "name": f["name"],
        "currency": f["currency"],
        "createdDate": created_date,
        "targetDate": target_date,
        "horizonDays": horizon_days,
        "startPrice": round(start_price, 2),
        "targetPrice": target_price,
        "expectedReturnPct": expected_ret_pct,
        "rangeLow": range_low,
        "rangeHigh": range_high,
        "direction": direction,
        "confidencePct": confidence_pct,
        "thesis": thesis,
        "engine": engine_label,
        "provider": used_provider,
        "isBacktest": backtest_mode,
        "calibratedWithHistory": bool(cal_note),
        "savedToCloud": False,
    }

    # Persist anonymized prediction to Supabase collective ledger (if configured)
    if supabase_client.enabled:
        saved = supabase_client.record_prediction(result, provider=used_provider)
        result["savedToCloud"] = saved
        bk = "Santander" if "SANTANDER" in ticker or ticker == "BSAC" else ("BICE" if "BICE" in ticker else ("IPSA" if ticker.endswith(".SN") else "Global"))
        supabase_client.log_interest("prediction", "stock", ticker, f["name"], bk, f"Predicción 30D ({direction})")
        # If backtest, verify immediately against today's real closing price so accuracy stats update instantly
        if saved and backtest_mode and series:
            final_p = float(series[-1]["close"])
            act_ret = ((final_p - start_price) / start_price) * 100.0
            act_dir = "ALCISTA" if act_ret >= 1.0 else ("BAJISTA" if act_ret <= -1.0 else "NEUTRAL")
            dir_hit = (direction == act_dir) or (direction == "ALCISTA" and act_ret > 0) or (direction == "BAJISTA" and act_ret < 0)
            in_b = range_low <= final_p <= range_high
            mape = abs((final_p - target_price) / final_p) * 100.0 if final_p > 0 else 0.0
            supabase_client.mark_prediction_verified(result["id"], final_p, act_ret, dir_hit, in_b, mape)

    return result

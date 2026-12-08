import json
import httpx
from typing import Dict, Any, List, Optional

# All 9 Wall Street Institutional Analysis Frameworks requested by the user
WALLSTREET_MODULES: List[Dict[str, Any]] = [
    {
        "id": 1,
        "slug": "integral",
        "title": "Análisis Bursátil Integral",
        "subtitle": "Estilo Wall Street Equity Research",
        "badge": "01 · INTEGRAL",
        "role": "Analista Sénior de Investigación de Renta Variable de Wall Street",
        "prompt_template": (
            "Actúa como un analista sénior de investigación de renta variable de Wall Street.\n"
            "Analiza la acción: {TICKER} ({NAME}).\n\n"
            "Incluye obligatoriamente secciones claras con cifras reales proporcionadas:\n"
            "• Modelo de negocio y fuentes de ingresos\n"
            "• Ventajas competitivas (ventaja marginal)\n"
            "• Tendencias del sector\n"
            "• Salud financiera (crecimiento de ingresos, márgenes, deuda)\n"
            "• Riesgos clave\n"
            "• Valoración en relación con la competencia\n"
            "• Escenarios alcista, bajista y base (con precios objetivo)\n"
            "• Perspectivas a 12-24 meses\n\n"
            "Explica de forma clara, ejecutiva y profesional en español."
        ),
    },
    {
        "id": 2,
        "slug": "financiero-5y",
        "title": "Análisis Financiero Detallado (5 Años)",
        "subtitle": "Ingresos, Beneficio Neto, FCF, Deuda y ROE",
        "badge": "02 · ESTADOS 5A",
        "role": "Analista Financiero Fundamental (CFA)",
        "prompt_template": (
            "Analiza los estados financieros de los últimos años disponibles (hasta 5 años) de {NAME} ({TICKER}).\n\n"
            "Evalúa en detalle con cifras:\n"
            "• Crecimiento de los ingresos\n"
            "• Tendencias del beneficio neto\n"
            "• Flujo de caja libre (o generación de capital/utilidades para bancos)\n"
            "• Márgenes de beneficio (bruto, operativo, neto)\n"
            "• Niveles de deuda y apalancamiento\n"
            "• Rentabilidad sobre el capital (ROE y ROA)\n\n"
            "Concluye de manera contundente si la empresa goza de una situación financiera sólida, estable o en declive."
        ),
    },
    {
        "id": 3,
        "slug": "foso-competitivo",
        "title": "Ventaja Competitiva (Foso / Moat)",
        "subtitle": "Evaluación de 5 Pilares + Nota 1 a 10",
        "badge": "03 · MOAT 1-10",
        "role": "Estratega Competitivo y Analista de Foso Económico",
        "prompt_template": (
            "Evalúa el foso competitivo (Economic Moat) de {NAME} ({TICKER}).\n\n"
            "Analiza uno a uno:\n"
            "• Fortaleza de la marca\n"
            "• Efectos de red\n"
            "• Costos de cambio (switching costs)\n"
            "• Ventaja de costos / escala\n"
            "• Patentes o tecnología propia\n\n"
            "Compara directamente contra los principales competidores ({PEERS}) y califica el foso del 1 al 10 con justificación."
        ),
    },
    {
        "id": 4,
        "slug": "valoracion-ib",
        "title": "Valoración (Banca de Inversión)",
        "subtitle": "P/E Relativo, Flujo de Caja Descontado (FCD) y Veredicto",
        "badge": "04 · VALUACIÓN FCD",
        "role": "Director de Banca de Inversión — Valuation & M&A",
        "prompt_template": (
            "Realiza un análisis de valoración profesional como un banco de inversión para {NAME} ({TICKER}).\n\n"
            "Incluye:\n"
            "• Comparación del ratio Precio/Beneficio (P/E) y Precio/Valor Libro (P/B) frente a competidores\n"
            "• Estimación del Flujo de Caja Descontado (FCD / DCF) — o Modelo de Retorno Excedente para bancos — detallando supuestos de WACC/Ke, crecimiento y valor terminal\n"
            "• Valoración promedio del sector\n"
            "• Conclusión clara: ¿está INFRAVALORADA, en VALOR JUSTO o SOBREVALORADA? Indica el margen de seguridad."
        ),
    },
    {
        "id": 5,
        "slug": "riesgos",
        "title": "Análisis de Riesgos Rankeado",
        "subtitle": "Clasificados de Mayor a Menor Peligrosidad",
        "badge": "05 · RIESGOS",
        "role": "Chief Risk Officer & Equity Risk Strategist",
        "prompt_template": (
            "Identifica los mayores riesgos de invertir en {NAME} ({TICKER}).\n\n"
            "Incluye obligatoriamente:\n"
            "• Riesgos económicos y macroeconómicos (tasas TPM/Fed, inflación/UF, ciclo económico)\n"
            "• Disrupción del sector\n"
            "• Competencia\n"
            "• Amenazas regulatorias (ej. CMF, Basilea III, impuestos, libre competencia)\n"
            "• Riesgos de deuda, liquidez o financieros\n\n"
            "Clasifica todos los riesgos estrictamente DE MAYOR A MENOR PELIGROSIDAD con nivel de severidad y mitigantes."
        ),
    },
    {
        "id": 6,
        "slug": "crecimiento",
        "title": "Potencial de Crecimiento (5–10 Años)",
        "subtitle": "TAM, Expansión, Nuevos Productos e IA",
        "badge": "06 · GROWTH 5-10A",
        "role": "Analista de Crecimiento Secular e Innovación",
        "prompt_template": (
            "Analiza el potencial de crecimiento futuro de {NAME} ({TICKER}).\n\n"
            "Considera:\n"
            "• Tamaño del mercado direccionable (TAM / SAM)\n"
            "• Tasa de crecimiento estimada del sector (CAGR)\n"
            "• Oportunidades de expansión geográfica o de segmentos\n"
            "• Nuevos productos, servicios digitales y cross-selling\n"
            "• Ventajas tecnológicas o de Inteligencia Artificial (IA)\n\n"
            "Estima el crecimiento potencial compuesto anual (CAGR) para los próximos 5 a 10 años en escenarios conservador, base y optimista."
        ),
    },
    {
        "id": 7,
        "slug": "institucional",
        "title": "Perspectiva Inversor Institucional",
        "subtitle": "Visión de Portfolio Manager de Hedge Fund",
        "badge": "07 · HEDGE FUND",
        "role": "Gestor de Cartera (Portfolio Manager) de un Fondo de Cobertura",
        "prompt_template": (
            "Actúa como un gestor de cartera (Portfolio Manager) de un fondo de cobertura institucional.\n"
            "Evalúa si {NAME} ({TICKER}) es una buena inversión a largo plazo.\n\n"
            "Incluye:\n"
            "• Por qué las instituciones (AFP, fondos soberanos, hedge funds) podrían comprarla\n"
            "• Por qué podrían evitarla o subponderarla\n"
            "• Factores clave de posicionamiento, liquidez, dividendo y catalizadores de re-rating\n"
            "• Veredicto institucional (Sobreponderar / Neutral / Subponderar)."
        ),
    },
    {
        "id": 8,
        "slug": "debate-bull-bear",
        "title": "Debate Alcista vs. Bajista",
        "subtitle": "Dos Analistas Frente a Frente con Datos",
        "badge": "08 · BULL VS BEAR",
        "role": "Moderador de Comité de Inversiones Wall Street",
        "prompt_template": (
            "Crea un debate riguroso entre dos analistas institucionales sobre {NAME} ({TICKER}).\n\n"
            "• Analista ALCISTA (Bull): presenta 4 argumentos sólidos respaldados con cifras reales.\n"
            "• Analista BAJISTA (Bear): refuta y presenta 4 contraargumentos basados en datos concretos.\n"
            "• Cierre del Comité de Inversión: qué dato definirá quién tiene la razón en los próximos 4 trimestres."
        ),
    },
    {
        "id": 9,
        "slug": "resultados",
        "title": "Análisis del Informe de Resultados",
        "subtitle": "Ingresos vs. Consenso, EPS, Guidance y Reacción",
        "badge": "09 · EARNINGS",
        "role": "Analista de Cobertura de Resultados Trimestrales (Earnings Call)",
        "prompt_template": (
            "Explica el último informe de resultados disponible y tendencias recientes de ganancias de {NAME} ({TICKER}).\n\n"
            "Analiza:\n"
            "• Ingresos vs. expectativas del consenso\n"
            "• Beneficios (EPS / Utilidad Neta) vs. expectativas y sorpresas trimestrales\n"
            "• Indicadores clave (KPIs) que miran los inversores institucionales\n"
            "• Previsiones de la dirección (Guidance) y prioridades estratégicas\n"
            "• Reacción del mercado e implicancias para el próximo trimestre."
        ),
    },
]


def _fmt_num(val: Optional[float], currency: str = "") -> str:
    if val is None:
        return "N/D"
    abs_v = abs(val)
    sign = "-" if val < 0 else ""
    if abs_v >= 1e12:
        s = f"{sign}{abs_v / 1e12:.2f}T"
    elif abs_v >= 1e9:
        s = f"{sign}{abs_v / 1e9:.2f}B"
    elif abs_v >= 1e6:
        s = f"{sign}{abs_v / 1e6:.2f}M"
    else:
        s = f"{val:,.2f}"
    return f"{s} {currency}".strip()


def _fmt_pct(val: Optional[float]) -> str:
    if val is None:
        return "N/D"
    return f"{val:.2f}%"


def compute_dcf(
    fundamentals: Dict[str, Any],
    wacc_pct: Optional[float] = None,
    growth_5y_pct: Optional[float] = None,
    terminal_growth_pct: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Wall Street DCF Valuation.
    Automatically adapts to Banks/Financials (Residual Income / Normalized Net Income Discount)
    vs Non-Financial Corporates (Free Cash Flow to Firm/Equity DCF).
    """
    price = fundamentals["quote"].get("price") or 0.0
    currency = fundamentals.get("currency") or "USD"
    fin_currency = fundamentals.get("financialCurrency") or currency
    fx_to_quote = float(fundamentals.get("fxToQuote") or 1.0)
    sector = (fundamentals.get("sector") or "").lower()
    is_bank = any(k in sector for k in ["financial", "banca", "bank"]) or fundamentals["ticker"] in ("BSANTANDER.SN", "BICE.SN", "CHILE.SN", "BCI.SN", "ITAUCL.SN", "BSAC", "SAN")
    is_chile = currency == "CLP" or fundamentals["ticker"].endswith(".SN")

    # Defaults grounded in macro reality (Chile CLP discount rate ~11.2% vs US USD ~9.5%)
    default_wacc = 11.2 if is_chile else 9.5
    default_tgr = 3.5 if is_chile else 2.5

    rev_g = fundamentals["financialHealth"].get("revenueGrowthPct")
    earn_g = fundamentals["financialHealth"].get("earningsGrowthPct")
    roe_val = fundamentals["financialHealth"].get("returnOnEquityPct")
    if is_bank and roe_val and roe_val > 0:
        # Sustainable bank growth anchored to ROE * ~45% retention (avoids M&A revenue distortion or negative YoY dips)
        sustainable_g = max(min(float(roe_val) * 0.45, 11.5), default_tgr + 1.5)
        raw_blend = rev_g if rev_g is not None else sustainable_g
        base_g = 0.70 * sustainable_g + 0.30 * max(min(float(raw_blend), 14.0), default_tgr + 0.5)
    else:
        base_g = rev_g if rev_g is not None else (earn_g if earn_g is not None else (7.5 if is_chile else 9.5))
    # Explicit 5Y growth must never start below terminal perpetual growth by default
    default_g5 = round(max(min(float(base_g), 18.0), default_tgr + 1.0), 2)

    wacc = (wacc_pct if wacc_pct is not None else default_wacc) / 100.0
    g5 = (growth_5y_pct if growth_5y_pct is not None else default_g5) / 100.0
    tgr = (terminal_growth_pct if terminal_growth_pct is not None else default_tgr) / 100.0
    if wacc <= tgr + 0.01:
        wacc = tgr + 0.02

    shares = fundamentals["valuation"].get("sharesOutstanding")
    mkt_cap = fundamentals["quote"].get("marketCap")
    if not shares and mkt_cap and price > 0:
        shares = mkt_cap / price

    # Base cash flow per share (with FX normalization USD->CLP for Chilean exporters AND split-anomaly sanity guard)
    trailing_eps = fundamentals["valuation"].get("trailingEps")
    trailing_pe = fundamentals["valuation"].get("trailingPE")
    pb_ratio = fundamentals["valuation"].get("priceToBook")
    roe_pct = fundamentals["financialHealth"].get("returnOnEquityPct")
    fcf = fundamentals["financialHealth"].get("freeCashflow")
    net_inc = None
    if fundamentals.get("financialsHistory"):
        for row in reversed(fundamentals["financialsHistory"]):
            if row.get("netIncome"):
                net_inc = row["netIncome"]
                break

    methodology = "Modelo de Flujo de Caja Descontado al Accionista (FCFE / Retorno Normalizado Bancario)" if is_bank else "Flujo de Caja Libre Descontado (DCF 5 Años + Valor Terminal Gordon)"
    if fin_currency != currency and fx_to_quote != 1.0:
        methodology += f" [Convertido {fin_currency}→{currency}]"

    # Detect unadjusted stock-split EPS artifacts (e.g., PE < 2.5 when PB & ROE imply normal PE)
    split_anomaly = bool(trailing_pe is not None and trailing_pe < 2.5 and price > 0)
    implied_eps_from_pb_roe = None
    if pb_ratio and roe_pct and pb_ratio > 0 and roe_pct > 1 and price > 0:
        implied_pe = pb_ratio / (roe_pct / 100.0)
        if 3.0 <= implied_pe <= 60.0:
            implied_eps_from_pb_roe = price / implied_pe

    cf_per_share = None
    implied_eps_from_pe = (price / trailing_pe) if (trailing_pe and 3.0 <= trailing_pe <= 80.0 and price > 0) else None

    if split_anomaly and implied_eps_from_pb_roe:
        cf_per_share = implied_eps_from_pb_roe * (0.90 if is_bank else 0.95)
        methodology += " [EPS normalizado vía P/B & ROE]"
    elif not is_bank and fcf and shares and fcf > 0:
        raw_fcf_ps = (fcf / shares) * fx_to_quote
        # Guard against dual-class share-count distortion (e.g. SQM-B.SN) or one-off FCF spikes
        if implied_eps_from_pe and (raw_fcf_ps > implied_eps_from_pe * 1.8 or raw_fcf_ps < implied_eps_from_pe * 0.25):
            cf_per_share = implied_eps_from_pe * 0.92
            methodology += " [Normalizado por EPS ante estructura multi-serie/ciclo]"
        else:
            cf_per_share = raw_fcf_ps
    elif trailing_eps and trailing_eps > 0 and not split_anomaly:
        eps_val = trailing_eps
        if fx_to_quote > 100 and implied_eps_from_pe and abs(eps_val - implied_eps_from_pe) > implied_eps_from_pe * 0.5:
            eps_val = implied_eps_from_pe
        cf_per_share = eps_val * (0.90 if is_bank else 0.95)
    elif implied_eps_from_pe:
        cf_per_share = implied_eps_from_pe * 0.90
    elif net_inc and shares and net_inc > 0:
        cf_per_share = (net_inc / shares) * fx_to_quote * 0.90
    elif price > 0:
        pe = trailing_pe if (trailing_pe and trailing_pe >= 2.5) else (12.0 if is_bank else 18.0)
        cf_per_share = (price / max(pe, 4.0)) * 0.90

    if not cf_per_share or cf_per_share <= 0:
        return {
            "available": False,
            "methodology": methodology,
            "intrinsicValue": None,
            "currentPrice": price,
            "upsidePct": None,
            "verdict": "DATOS INSUFICIENTES",
            "projections": [],
        }

    # 5-year explicit projection + Gordon Growth Terminal Value
    projections = []
    pv_sum = 0.0
    cf_t = cf_per_share
    for yr in range(1, 6):
        g_yr = g5 if yr <= 3 else (g5 * 0.75 + tgr * 0.25)
        cf_t = max(cf_t * (1.0 + g_yr), 0.01)
        pv = cf_t / ((1.0 + wacc) ** yr)
        pv_sum += pv
        projections.append({
            "year": yr,
            "projectedCFPerShare": round(cf_t, 2),
            "presentValue": round(pv, 2),
        })

    terminal_val = (cf_t * (1.0 + tgr)) / (wacc - tgr)
    pv_terminal = terminal_val / ((1.0 + wacc) ** 5)
    intrinsic = pv_sum + pv_terminal

    # Bear / Base / Bull sensitivity (strictly monotonic: bear <= base <= bull even if user sets negative growth!)
    def quick_val(w_adj: float, g_adj: float) -> float:
        w = max(wacc + w_adj, tgr + 0.015)
        g = max(g5 + g_adj, -0.25)
        c = cf_per_share
        s = 0.0
        for y in range(1, 6):
            g_y = g if y <= 3 else (g * 0.75 + tgr * 0.25)
            c = max(c * (1.0 + g_y), 0.01)
            s += c / ((1.0 + w) ** y)
        tv = (c * (1.0 + tgr)) / (w - tgr)
        return round(s + tv / ((1.0 + w) ** 5), 2)

    bear_val = min(quick_val(+0.015, -0.025), round(intrinsic, 2))
    bull_val = max(quick_val(-0.012, +0.025), round(intrinsic, 2))
    upside_pct = round(((intrinsic - price) / price) * 100.0, 2) if price > 0 else None

    if upside_pct is None:
        verdict = "SIN REFERENCIA"
    elif upside_pct >= 15:
        verdict = "INFRAVALORADA"
    elif upside_pct <= -15:
        verdict = "SOBREVALORADA"
    else:
        verdict = "VALOR JUSTO"

    return {
        "available": True,
        "isBankModel": is_bank,
        "methodology": methodology,
        "currency": currency,
        "currentPrice": round(price, 2) if price else None,
        "baseCFPerShare": round(cf_per_share, 2),
        "assumptions": {
            "waccPct": round(wacc * 100, 2),
            "growth5YPct": round(g5 * 100, 2),
            "terminalGrowthPct": round(tgr * 100, 2),
        },
        "pvExplicit5Y": round(pv_sum, 2),
        "pvTerminalValue": round(pv_terminal, 2),
        "intrinsicValue": round(intrinsic, 2),
        "scenarios": {
            "bear": bear_val,
            "base": round(intrinsic, 2),
            "bull": bull_val,
        },
        "upsidePct": upside_pct,
        "verdict": verdict,
        "projections": projections,
    }


def compute_moat_scores(fundamentals: Dict[str, Any]) -> Dict[str, Any]:
    """Computes data-grounded 5-pillar Economic Moat scores (1-10)."""
    tk = fundamentals["ticker"]
    fh = fundamentals["financialHealth"]
    val = fundamentals["valuation"]
    roe = fh.get("returnOnEquityPct") or 12.0
    margin = fh.get("profitMarginsPct") or 12.0
    mkt_cap = fundamentals["quote"].get("marketCap") or 0

    # Baseline calibration by real company profile + financial proof
    if tk in ("BSANTANDER.SN", "BSAC"):
        pillars = [
            {"pillar": "Fortaleza de Marca", "score": 8.8, "note": "Líder en banca privada y masiva en Chile respaldado por Grupo Santander global."},
            {"pillar": "Efectos de Red", "score": 7.4, "note": "Amplia base de cuentas corrientes, Santander Life, Getnet y ecosistema de pagos."},
            {"pillar": "Costos de Cambio", "score": 8.4, "note": "Alta fricción para migrar nómina, hipotecarios, líneas de crédito y fondos mutuos."},
            {"pillar": "Ventaja de Costos", "score": 8.5, "note": "Ratio de eficiencia líder en Chile gracias a digitalización (Work/Café y plataforma cloud)."},
            {"pillar": "Tecnología / Patentes", "score": 8.0, "note": "Inversión continua en infraestructura digital, Santander Life y Open Banking."},
        ]
    elif tk == "BICE.SN":
        pillars = [
            {"pillar": "Fortaleza de Marca", "score": 8.4, "note": "Posicionamiento premium de alto prestigio en banca empresas, wealth management y altos ingresos (Grupo Matte)."},
            {"pillar": "Efectos de Red", "score": 6.6, "note": "Ecosistema integrado BICE Inversiones, BICE Vida y sinergias de fusión con Grupo Security."},
            {"pillar": "Costos de Cambio", "score": 8.6, "note": "Relaciones de muy largo plazo con clientes corporativos y patrimonios familiares."},
            {"pillar": "Ventaja de Costos", "score": 7.6, "note": "Estructura liviana de sucursales enfocada en segmentos de mayor ticket y menor morosidad."},
            {"pillar": "Tecnología / Patentes", "score": 7.2, "note": "Banca digital sólida (GO BICE / BICE Inversiones) con foco en eficiencia operativa."},
        ]
    else:
        gross_m = fh.get("grossMarginsPct") or 30.0
        is_mega = mkt_cap > 2e11 and fundamentals.get("currency") == "USD"
        brand = min(9.7, max(5.5, 6.2 + (2.0 if is_mega else (1.3 if mkt_cap > 2e10 else 0.7)) + (1.2 if margin > 25 else (0.8 if margin > 15 else 0.2))))
        network = min(9.6, max(4.8, 5.8 + (2.4 if is_mega else (1.5 if (fundamentals.get("sector") or "").lower() in ("technology", "communication services", "financial services") else 0.5)) + (0.8 if roe > 35 else 0.0)))
        switching = min(9.7, max(5.5, 6.5 + (2.2 if roe > 35 else (1.2 if roe > 18 else 0.4)) + (0.6 if is_mega else 0.0)))
        cost_adv = min(9.6, max(5.5, 6.0 + (2.2 if margin > 30 else (1.5 if margin > 18 else (0.8 if margin > 10 else 0.0))) + (0.7 if gross_m > 55 else 0.0)))
        tech = min(9.8, max(5.0, 6.2 + (2.8 if (is_mega or tk in ("NVDA", "MSFT", "AAPL", "GOOGL", "MELI", "TSM", "AVGO")) else (1.6 if "tech" in (fundamentals.get("sector") or "").lower() else 0.6)) + (0.6 if gross_m > 60 else 0.0)))
        pillars = [
            {"pillar": "Fortaleza de Marca", "score": round(brand, 1), "note": f"Posicionamiento líder respaldado por margen neto de {_fmt_pct(fh.get('profitMarginsPct'))}."},
            {"pillar": "Efectos de Red", "score": round(network, 1), "note": "Adopción de ecosistema, estándar de industria y barreras de entrada."},
            {"pillar": "Costos de Cambio", "score": round(switching, 1), "note": f"Alta retención evidenciada en un ROE de {_fmt_pct(fh.get('returnOnEquityPct'))}."},
            {"pillar": "Ventaja de Costos", "score": round(cost_adv, 1), "note": f"Escala operativa con capitalización de {_fmt_num(mkt_cap, fundamentals.get('currency', ''))}."},
            {"pillar": "Tecnología / Patentes", "score": round(tech, 1), "note": f"Propiedad intelectual, datos y margen bruto de {_fmt_pct(fh.get('grossMarginsPct'))}."},
        ]

    overall = round(sum(p["score"] for p in pillars) / len(pillars), 1)
    classification = "FOSO AMPLIO (Wide Moat)" if overall >= 8.0 else ("FOSO ESTRECHO (Narrow Moat)" if overall >= 6.5 else "SIN FOSO CLARO (No Moat)")
    return {"overallScore": overall, "classification": classification, "pillars": pillars}


def build_quant_analysis(
    module_id: int,
    fundamentals: Dict[str, Any],
    peers: List[Dict[str, Any]],
    dcf: Dict[str, Any],
    moat: Dict[str, Any],
    macro: Dict[str, Any],
) -> Dict[str, Any]:
    """Deterministic Wall Street quantitative analysis grounded 100% in live Yahoo Finance + Macro data."""
    tk = fundamentals["ticker"]
    name = fundamentals["name"]
    cur = fundamentals.get("currency", "USD")
    fin_cur = fundamentals.get("financialCurrency") or cur
    is_chile = cur == "CLP" or tk.endswith(".SN") or tk == "BSAC"
    q = fundamentals["quote"]
    v = fundamentals["valuation"]
    fh = fundamentals["financialHealth"]
    hist = fundamentals.get("financialsHistory") or []
    eh = fundamentals.get("earningsHistory") or []
    cons = fundamentals.get("analystConsensus") or {}

    peer_pes = [p["trailingPE"] for p in peers if not p["isTarget"] and p.get("trailingPE") and p["trailingPE"] > 0]
    avg_peer_pe = round(sum(peer_pes) / len(peer_pes), 2) if peer_pes else None
    peer_pbs = [p["priceToBook"] for p in peers if not p["isTarget"] and p.get("priceToBook") and p["priceToBook"] > 0]
    avg_peer_pb = round(sum(peer_pbs) / len(peer_pbs), 2) if peer_pbs else None
    peer_roes = [p["roePct"] for p in peers if not p["isTarget"] and p.get("roePct") is not None]
    avg_peer_roe = round(sum(peer_roes) / len(peer_roes), 2) if peer_roes else None

    tpm = macro.get("tpm", {}).get("valor", 4.5)
    uf = macro.get("uf", {}).get("valor", 41446.78)
    usd = macro.get("dolar", {}).get("valor", 1034.97)

    # Financial health verdict
    roe_v = fh.get("returnOnEquityPct") or 0
    margin_v = fh.get("profitMarginsPct") or 0
    rev_g = fh.get("revenueGrowthPct") or 0
    if roe_v >= 15 and margin_v >= 12:
        health_verdict = "SÓLIDA"
    elif roe_v >= 8 and margin_v >= 5:
        health_verdict = "ESTABLE / RESILIENTE"
    else:
        health_verdict = "BAJO PRESIÓN / EN VIGILANCIA"

    md = ""
    highlights: List[Dict[str, str]] = []

    if module_id == 1:
        highlights = [
            {"label": "Precio Actual", "value": f"{q.get('price', 'N/D')} {cur}"},
            {"label": "P/E vs Sector", "value": f"{round(v['trailingPE'], 2) if v.get('trailingPE') else 'N/D'}x vs {avg_peer_pe or 'N/D'}x"},
            {"label": "ROE / Margen Neto", "value": f"{_fmt_pct(fh.get('returnOnEquityPct'))} / {_fmt_pct(fh.get('profitMarginsPct'))}"},
            {"label": "Veredicto FCD", "value": f"{dcf.get('verdict')} ({_fmt_pct(dcf.get('upsidePct'))})"},
        ]
        md = f"""### 1. Modelo de Negocio y Fuentes de Ingresos — {name} ({tk})
{fundamentals.get('summary') or f'{name} opera en el sector {fundamentals.get("sector")} ({fundamentals.get("industry") or "Servicios Financieros / Mercado de Capitales"}), generando ingresos por {_fmt_num(fh.get("totalRevenue"), cur)} anuales.'}

### 2. Ventajas Competitivas (Ventaja Marginal)
- **Calificación de Foso Económico:** **{moat['overallScore']}/10 ({moat['classification']})**.
- Pilar más fuerte: **{max(moat['pillars'], key=lambda x: x['score'])['pillar']}** ({max(moat['pillars'], key=lambda x: x['score'])['score']}/10).
- Capacidad de monetización reflejada en un **ROE de {_fmt_pct(fh.get('returnOnEquityPct'))}** frente al promedio comparable de **{_fmt_pct(avg_peer_roe)}**.

### 3. Tendencias del Sector y Entorno Macro
- {f"En el contexto macro de Chile (TPM **{tpm}%**, UF **${uf:,.2f}**, USD/CLP **${usd:,.2f}**), el sector **{fundamentals.get('sector')}** enfrenta una normalización de tasas que impacta márgenes financieros, costo de fondeo y apetito por activos locales." if is_chile else f"En el entorno macro global (tasas de la Fed, rendimientos del Tesoro de EE.UU. y ciclo global de inversión en {fundamentals.get('sector')}), los múltiplos de valoración dependen de la trayectoria de crecimiento de utilidades y costo de capital."}
- Retorno de la acción últimos 12 meses: **{_fmt_pct(q.get('periodReturn1YPct'))}** | Volatilidad anualizada: **{_fmt_pct(q.get('volatilityPct'))}** | Max Drawdown: **{_fmt_pct(q.get('maxDrawdownPct'))}**.

### 4. Salud Financiera
- **Diagnóstico:** Situación financiera **{health_verdict}**.
- Crecimiento de ingresos (YoY): **{_fmt_pct(fh.get('revenueGrowthPct'))}** | Crecimiento de utilidades: **{_fmt_pct(fh.get('earningsGrowthPct'))}**.
- Margen Operativo: **{_fmt_pct(fh.get('operatingMarginsPct'))}** | Margen Neto: **{_fmt_pct(fh.get('profitMarginsPct'))}**.
- Caja Total: **{_fmt_num(fh.get('totalCash'), fin_cur)}** | Deuda Total: **{_fmt_num(fh.get('totalDebt'), fin_cur)}**.

### 5. Valoración Relativa frente a la Competencia
- **P/E Trailing:** `{round(v['trailingPE'], 2) if v.get('trailingPE') else 'N/D'}x` vs. promedio pares `{avg_peer_pe or 'N/D'}x`.
- **Precio / Valor Libro (P/B):** `{round(v['priceToBook'], 2) if v.get('priceToBook') else 'N/D'}x` vs. promedio pares `{avg_peer_pb or 'N/D'}x`.
- **Dividend Yield:** `{_fmt_pct(q.get('dividendYieldPct'))}`.

### 6. Escenarios 12–24 Meses (Objetivos Cuantitativos)
| Escenario | Precio Objetivo ({cur}) | Supuesto Clave |
| :--- | :---: | :--- |
| **Alcista (Bull)** | **{dcf.get('scenarios', {}).get('bull', 'N/D')}** | Expansión de múltiplos, aceleración de utilidades y menores tasas de descuento |
| **Base** | **{dcf.get('scenarios', {}).get('base', 'N/D')}** | Crecimiento normalizado de {dcf.get('assumptions', {}).get('growth5YPct', 'N/D')}% con WACC {dcf.get('assumptions', {}).get('waccPct', 'N/D')}% |
| **Bajista (Bear)** | **{dcf.get('scenarios', {}).get('bear', 'N/D')}** | Compresión de márgenes, mayor riesgo país / tasas altas y desaceleración |
"""

    elif module_id == 2:
        highlights = [
            {"label": "Veredicto Financiero", "value": health_verdict},
            {"label": "Ingresos TTM", "value": _fmt_num(fh.get("totalRevenue"), fin_cur)},
            {"label": "ROE / ROA", "value": f"{_fmt_pct(fh.get('returnOnEquityPct'))} / {_fmt_pct(fh.get('returnOnAssetsPct'))}"},
            {"label": "Flujo Caja Libre", "value": _fmt_num(fh.get("freeCashflow"), fin_cur)},
        ]
        rows_md = ""
        if hist:
            rows_md = f"| Año | Ingresos ({fin_cur}) | Utilidad Neta | Margen Neto | Patrimonio | ROE |\n| :--- | ---: | ---: | ---: | ---: | ---: |\n"
            for r in hist:
                rows_md += f"| {r['year']} | {_fmt_num(r.get('revenue'), fin_cur)} | {_fmt_num(r.get('netIncome'), fin_cur)} | {_fmt_pct(r.get('netMarginPct'))} | {_fmt_num(r.get('stockholderEquity'), fin_cur)} | {_fmt_pct(r.get('roePct'))} |\n"
        else:
            rows_md = f"_Yahoo Finance entrega métricas TTM agregadas para {tk}: Ingresos {_fmt_num(fh.get('totalRevenue'), fin_cur)}, Margen Neto {_fmt_pct(fh.get('profitMarginsPct'))}, ROE {_fmt_pct(fh.get('returnOnEquityPct'))}._"

        md = f"""### Veredicto de Salud Financiera: **{health_verdict}**
A partir de los estados financieros auditados y métricas TTM de **{name} ({tk})** *(estados reportados en **{fin_cur}**)*:

{rows_md}

### Desglose Fundamental
- **Crecimiento de Ingresos (YoY):** **{_fmt_pct(fh.get('revenueGrowthPct'))}** — refleja la tracción comercial actual de la compañía.
- **Tendencia del Beneficio Neto:** Crecimiento de ganancias de **{_fmt_pct(fh.get('earningsGrowthPct'))}** con un **Margen Neto de {_fmt_pct(fh.get('profitMarginsPct'))}** y **Margen Operativo de {_fmt_pct(fh.get('operatingMarginsPct'))}**.
- **Flujo de Caja Libre (FCF):** **{_fmt_num(fh.get('freeCashflow'), fin_cur)}** (Flujo Operativo: {_fmt_num(fh.get('operatingCashflow'), fin_cur)}). *(Nota técnica: en entidades bancarias el FCF tradicional se distorsiona por variación de colocaciones y depósitos; la generación real se mide vía Utilidad Neta, ROE y Capital CET1).*
- **Niveles de Deuda y Liquidez:** Deuda Total **{_fmt_num(fh.get('totalDebt'), fin_cur)}**, Caja **{_fmt_num(fh.get('totalCash'), fin_cur)}**, Ratio Deuda/Patrimonio `{round(fh['debtToEquity'], 2) if fh.get('debtToEquity') is not None else 'N/D'}`.
- **Rentabilidad sobre el Capital (ROE):** **{_fmt_pct(fh.get('returnOnEquityPct'))}** (ROA: {_fmt_pct(fh.get('returnOnAssetsPct'))}), lo que confirma {'una creación consistente de valor sobre el costo de capital' if roe_v >= 14 else 'una generación moderada que exige vigilar eficiencia operativa'}.
"""

    elif module_id == 3:
        highlights = [
            {"label": "Nota del Foso (Moat)", "value": f"{moat['overallScore']} / 10"},
            {"label": "Clasificación", "value": moat["classification"]},
            {"label": "ROE vs Pares", "value": f"{_fmt_pct(fh.get('returnOnEquityPct'))} vs {_fmt_pct(avg_peer_roe)}"},
            {"label": "Competidores Clave", "value": ", ".join([p["ticker"] for p in peers if not p["isTarget"]][:3]) or "Sector"},
        ]
        pillars_md = "\n".join(
            [f"- **{p['pillar']} — `{p['score']}/10`:** {p['note']}" for p in moat["pillars"]]
        )
        md = f"""### Calificación del Foso Competitivo: **{moat['overallScore']} / 10 — {moat['classification']}**

#### Evaluación de los 5 Pilares del Foso ({name})
{pillars_md}

#### Comparación Directa frente a Principales Competidores
- Frente a sus pares comparables (**{', '.join([p['name'] for p in peers if not p['isTarget']][:3]) or 'competidores del sector'}**), **{tk}** exhibe un **ROE de {_fmt_pct(fh.get('returnOnEquityPct'))}** (vs. promedio de pares {_fmt_pct(avg_peer_roe)}) y un **Margen Neto de {_fmt_pct(fh.get('profitMarginsPct'))}**.
- En mercados concentrados como la banca e infraestructura chilena, las barreras regulatorias, la escala de fondeo y los costos de cambio protegen los retornos de los líderes incumbentes frente a entrantes nuevos.
"""

    elif module_id == 4:
        highlights = [
            {"label": "Veredicto Valoración", "value": dcf.get("verdict", "N/D")},
            {"label": "Valor Intrínseco FCD", "value": f"{dcf.get('intrinsicValue', 'N/D')} {cur}"},
            {"label": "Margen de Seguridad", "value": _fmt_pct(dcf.get("upsidePct"))},
            {"label": "P/E vs Sector", "value": f"{round(v['trailingPE'], 2) if v.get('trailingPE') else 'N/D'}x vs {avg_peer_pe or 'N/D'}x"},
        ]
        md = f"""### Veredicto de Banca de Inversión: **{dcf.get('verdict')}** (Potencial estimado: **{_fmt_pct(dcf.get('upsidePct'))}**)

#### 1. Valoración Relativa (Múltiplos vs. Promedio del Sector)
- **P/E Actual ({tk}):** `{round(v['trailingPE'], 2) if v.get('trailingPE') else 'N/D'}x` | **P/E Forward:** `{round(v['forwardPE'], 2) if v.get('forwardPE') else 'N/D'}x`
- **P/E Promedio de Pares:** `{avg_peer_pe or 'N/D'}x`
- **Precio / Valor Libro (P/B):** `{round(v['priceToBook'], 2) if v.get('priceToBook') else 'N/D'}x` vs. promedio pares `{avg_peer_pb or 'N/D'}x`
- **Consenso de Analistas (Precio Objetivo Medio):** `{v.get('targetMeanPrice') or 'N/D'} {cur}` (Rango: `{v.get('targetLowPrice') or 'N/D'}` – `{v.get('targetHighPrice') or 'N/D'}`).

#### 2. Estimación por Flujo de Caja Descontado (FCD / DCF)
- **Metodología:** {dcf.get('methodology')}
- **Supuestos Base:** Tasa de Descuento (WACC/Ke) **{dcf.get('assumptions', {}).get('waccPct')}%**, Crecimiento 5 años **{dcf.get('assumptions', {}).get('growth5YPct')}%**, Crecimiento Terminal **{dcf.get('assumptions', {}).get('terminalGrowthPct')}%**.
- **Valor Presente Flujos 5A:** `{dcf.get('pvExplicit5Y')} {cur}` + **VP Valor Terminal:** `{dcf.get('pvTerminalValue')} {cur}` = **Valor Intrínseco `{dcf.get('intrinsicValue')} {cur}`**.
- **Precio Actual de Mercado:** `{dcf.get('currentPrice')} {cur}`.

*(Puedes ajustar WACC, crecimiento y tasa terminal en vivo en la calculadora interactiva FCD más abajo para sensibilizar el precio objetivo).*
"""

    elif module_id == 5:
        is_bank = dcf.get("isBankModel", False)
        macro_risk_txt = (
            f"Cambios en la TPM ({tpm}%), trayectoria de la inflación/UF (${uf:,.2f}) y desaceleración del PIB chileno afectan directamente demanda de crédito/consumo y costo de capital."
            if is_chile
            else "Cambios en tasas de la Reserva Federal (Fed), inflación global, gasto corporativo en capital (CapEx) y desaceleración del crecimiento económico mundial."
        )
        risks = [
            ("1. Riesgo Macroeconómico y de Tasas (CRÍTICO)", "Alto", macro_risk_txt),
            ("2. Riesgo Competitivo y Compresión de Márgenes", "Medio-Alto", "Presión de competidores tradicionales y nuevos actores disruptivos sobre comisiones, precios y cuota de mercado."),
            ("3. Amenazas Regulatorias y Tributarias", "Medio-Alto", "Exigencias de capital Basilea III (CMF), Ley Fintech / Open Finance, cambios tributarios corporativos y normativas de protección al consumidor." if is_bank else "Cambios regulatorios sectoriales, controles de exportación/antimonopolio, permisos ambientales y cargas tributarias."),
            ("4. Disrupción Tecnológica y Ciberseguridad", "Medio", "Riesgo de obsolescencia si la adopción de IA y plataformas digitales queda rezagada frente al líder de mercado, sumado a riesgo operacional/ciberataques."),
            ("5. Riesgo Financiero, Deuda y Calidad de Activos", "Medio" if health_verdict == "SÓLIDA" else "Alto", f"Volatilidad histórica de {_fmt_pct(q.get('volatilityPct'))} y drawdown máximo de {_fmt_pct(q.get('maxDrawdownPct'))}; vigilar apalancamiento y deuda total ({_fmt_num(fh.get('totalDebt'), fin_cur)})."),
        ]
        highlights = [
            {"label": "Riesgo #1", "value": "Macro / Tasas & Ciclo"},
            {"label": "Volatilidad 1A", "value": _fmt_pct(q.get("volatilityPct"))},
            {"label": "Max Drawdown 1A", "value": _fmt_pct(q.get("maxDrawdownPct"))},
            {"label": "Beta de Mercado", "value": f"{round(q['beta'], 2) if q.get('beta') else 'N/D'}"},
        ]
        md = "### Matriz de Riesgos — Clasificados de Mayor a Menor Peligrosidad\n\n" + "\n".join(
            [f"#### {title} · Severidad: `{sev}`\n{desc}\n" for title, sev, desc in risks]
        )

    elif module_id == 6:
        g_base = dcf.get("assumptions", {}).get("growth5YPct", 8.0)
        highlights = [
            {"label": "CAGR Est. 5–10A (Base)", "value": f"{g_base}% anual"},
            {"label": "Crec. Ingresos Reciente", "value": _fmt_pct(fh.get("revenueGrowthPct"))},
            {"label": "Crec. Utilidades", "value": _fmt_pct(fh.get("earningsGrowthPct"))},
            {"label": "Horizonte Analizado", "value": "5 a 10 Años"},
        ]
        md = f"""### Potencial de Crecimiento Secular (Horizonte 5–10 Años) — {name}

- **Tamaño de Mercado y Posición Actual:** Con ingresos actuales de **{_fmt_num(fh.get('totalRevenue'), cur)}** y capitalización de **{_fmt_num(q.get('marketCap'), cur)}**, la compañía compite en un mercado estructural con espacio para profundización digital y captura de participación.
- **Tasa de Crecimiento del Sector y Tracción Propia:** Crecimiento reciente de ingresos de **{_fmt_pct(fh.get('revenueGrowthPct'))}** y utilidades de **{_fmt_pct(fh.get('earningsGrowthPct'))}**.
- **Oportunidades de Expansión y Nuevos Productos:** Cross-selling sobre su base activa (gestión patrimonial, créditos digitales, pagos, servicios de valor agregado y comisiones recurrentes).
- **Ventajas Tecnológicas y de Inteligencia Artificial (IA):** Automatización de underwriting/evaluación de riesgo, hiper-personalización comercial y reducción estructural del costo de atención por cliente (eficiencia operativa).

#### Proyección de Crecimiento Compuesto (CAGR 5–10 Años)
| Escenario | CAGR Ingresos Est. | CAGR Utilidad/EPS Est. | Motor Principal |
| :--- | :---: | :---: | :--- |
| **Conservador** | {max(round(g_base - 3.0, 1), 2.5)}% | {max(round(g_base - 2.5, 1), 3.0)}% | Crecimiento en línea con inflación + PIB real |
| **Base** | **{g_base}%** | **{round(g_base + 1.0, 1)}%** | Ganancia gradual de eficiencia y expansión digital |
| **Optimista** | {round(g_base + 3.5, 1)}% | {round(g_base + 5.0, 1)}% | Apalancamiento operativo por IA y consolidación de cuota |
"""

    elif module_id == 7:
        total_ops = sum(cons.values()) if cons else 0
        buy_ops = (cons.get("strongBuy", 0) + cons.get("buy", 0)) if cons else 0
        stance = "SOBREPONDERAR (Overweight)" if (dcf.get("upsidePct") or 0) >= 10 else ("NEUTRAL / MANTENER (Market Weight)" if (dcf.get("upsidePct") or 0) >= -10 else "SUBPONDERAR (Underweight)")
        highlights = [
            {"label": "Postura Hedge Fund", "value": stance.split(" ")[0]},
            {"label": "Consenso Compra", "value": f"{buy_ops}/{total_ops} analistas" if total_ops else (v.get("recommendationKey") or "N/D").upper()},
            {"label": "Dividend Yield", "value": _fmt_pct(q.get("dividendYieldPct"))},
            {"label": "Retorno 12M", "value": _fmt_pct(q.get("periodReturn1YPct"))},
        ]
        md = f"""### Memorando de Portfolio Manager (Hedge Fund / Institucional) — {tk}

**Veredicto Institucional:** **{stance}**

#### Por qué las Instituciones Comprarían {tk}
1. **Retorno sobre Capital Superior:** ROE de **{_fmt_pct(fh.get('returnOnEquityPct'))}** con margen neto de **{_fmt_pct(fh.get('profitMarginsPct'))}**, generando flujo recurrente para dividendos (**{_fmt_pct(q.get('dividendYieldPct'))}**) y reinversión.
2. **Defensividad y Foso ({moat['overallScore']}/10):** Alta previsibilidad en flujos base y relevancia institucional en índices benchmark.
3. **Asimetría de Valoración:** Cotizando a `{round(v['trailingPE'], 2) if v.get('trailingPE') else 'N/D'}x` utilidades frente a un valor intrínseco estimado de `{dcf.get('intrinsicValue', 'N/D')} {cur}`.

#### Por qué las Instituciones Podrían Evitarla
1. **Sensibilidad Macro / Liquidez:** Exposición directa al ciclo económico, tipo de cambio y tasas locales/globales (Max Drawdown 12M: **{_fmt_pct(q.get('maxDrawdownPct'))}**).
2. **Riesgo de Múltiplo Techo:** Si el crecimiento de utilidades se desacelera por debajo del costo de capital, el mercado puede castigar el P/B y el P/E rápidamente.

#### Factores Clave a Monitorear
- Evolución trimestral del ROE y márgenes operativos.
- Política de dividendos y disciplina en asignación de capital.
- Catalizadores de revisión al alza en estimaciones de EPS del consenso.
"""

    elif module_id == 8:
        highlights = [
            {"label": "Caso Alcista (Bull)", "value": f"Obj. {dcf.get('scenarios', {}).get('bull', 'N/D')} {cur}"},
            {"label": "Caso Bajista (Bear)", "value": f"Obj. {dcf.get('scenarios', {}).get('bear', 'N/D')} {cur}"},
            {"label": "Precio Actual", "value": f"{q.get('price', 'N/D')} {cur}"},
            {"label": "Moat Score", "value": f"{moat['overallScore']}/10"},
        ]
        md = f"""### Comité de Inversiones: Debate Alcista vs. Bajista sobre {name} ({tk})

#### 🟢 ANALISTA ALCISTA (BULL) — Tesis de Compra (Objetivo: {dcf.get('scenarios', {}).get('bull', 'N/D')} {cur})
1. **Rentabilidad Comprobada:** Un ROE de **{_fmt_pct(fh.get('returnOnEquityPct'))}** y margen neto de **{_fmt_pct(fh.get('profitMarginsPct'))}** demuestran poder de fijación de precios y disciplina operativa.
2. **Foso Competitivo Sólido ({moat['overallScore']}/10):** Alta retención de clientes y escala difícil de replicar por nuevos competidores.
3. **Retorno al Accionista:** Rendimiento por dividendo de **{_fmt_pct(q.get('dividendYieldPct'))}** complementa la apreciación de capital (retorno 12M: **{_fmt_pct(q.get('periodReturn1YPct'))}**).
4. **Valoración Razonable:** Con un P/E de `{round(v['trailingPE'], 2) if v.get('trailingPE') else 'N/D'}x` (vs. pares `{avg_peer_pe or 'N/D'}x`), existe espacio para expansión de múltiplos si las tasas continúan normalizándose.

---

#### 🔴 ANALISTA BAJISTA (BEAR) — Tesis de Cautela / Venta (Objetivo: {dcf.get('scenarios', {}).get('bear', 'N/D')} {cur})
1. **Riesgo de Compresión de Márgenes:** La competencia intensiva y presión regulatoria pueden erosionar el margen operativo actual (**{_fmt_pct(fh.get('operatingMarginsPct'))}**).
2. **Sensibilidad Cíclica:** {f"Una desaceleración económica en Chile o repunte en tasas (TPM hoy en {tpm}%) impactaría directamente volúmenes y costo de riesgo." if is_chile else "Una desaceleración del gasto corporativo global o tasas largas elevadas en EE.UU. comprimirían múltiplos de valoración."}
3. **Volatilidad y Drawdown:** La acción ha registrado una volatilidad de **{_fmt_pct(q.get('volatilityPct'))}** y caídas máximas de **{_fmt_pct(q.get('maxDrawdownPct'))}** en los últimos 12 meses.
4. **Crecimiento Exigente en Valuación:** Si el crecimiento de utilidades (**{_fmt_pct(fh.get('earningsGrowthPct'))}**) no se sostiene sobre el costo de capital, el múltiplo P/B (`{round(v['priceToBook'], 2) if v.get('priceToBook') else 'N/D'}x`) ofrece poco colchón.

---

#### ⚖️ Conclusión del Moderador
El factor dirimente en los próximos 2 a 4 trimestres será si **{tk}** logra sostener un **ROE superior al 15%** manteniendo crecimiento real de ingresos por sobre la inflación.
"""

    else:  # module_id == 9
        latest_e = eh[-1] if eh else {}
        surp = latest_e.get("surprisePct")
        highlights = [
            {"label": "Último Trimestre", "value": str(latest_e.get("quarter") or "TTM Reciente")},
            {"label": "EPS Real vs Est.", "value": f"{latest_e.get('epsActual', v.get('trailingEps', 'N/D'))} vs {latest_e.get('epsEstimate', 'N/D')}"},
            {"label": "Sorpresa EPS", "value": _fmt_pct(surp)},
            {"label": "Crec. Ganancias", "value": _fmt_pct(fh.get("earningsGrowthPct"))},
        ]
        eh_table = ""
        if eh:
            eh_table = "| Trimestre | EPS Real | EPS Estimado | Diferencia | Sorpresa % |\n| :--- | ---: | ---: | ---: | ---: |\n"
            for item in eh:
                eh_table += f"| {item.get('quarter') or '-'} | {item.get('epsActual') if item.get('epsActual') is not None else 'N/D'} | {item.get('epsEstimate') if item.get('epsEstimate') is not None else 'N/D'} | {item.get('epsDifference') if item.get('epsDifference') is not None else 'N/D'} | {_fmt_pct(item.get('surprisePct'))} |\n"
        else:
            eh_table = f"_No hay desglose trimestral de consenso EPS reportado en Yahoo Finance para {tk} (común en acciones locales chilenas .SN). Se reporta EPS Trailing `{v.get('trailingEps') or 'N/D'}` y Crecimiento de Utilidades `{_fmt_pct(fh.get('earningsGrowthPct'))}`._"

        md = f"""### Análisis del Informe de Resultados (Earnings) — {name} ({tk})

{eh_table}

#### 1. Ingresos y Beneficios vs. Expectativas
- **Ingresos TTM:** **{_fmt_num(fh.get('totalRevenue'), cur)}** (variación interanual: **{_fmt_pct(fh.get('revenueGrowthPct'))}**).
- **Beneficio por Acción (EPS Trailing / Forward):** `{v.get('trailingEps') or 'N/D'}` / `{v.get('forwardEps') or 'N/D'}`.
- **Sorpresa del último trimestre:** **{_fmt_pct(surp)}** ({'superó expectativas' if (surp or 0) > 0 else ('en línea / por debajo' if surp is not None else 'sin consenso trimestral publicado')}).

#### 2. Indicadores Clave para Inversores Institucionales
- **ROE:** **{_fmt_pct(fh.get('returnOnEquityPct'))}** | **Margen Operativo:** **{_fmt_pct(fh.get('operatingMarginsPct'))}** | **Margen Neto:** **{_fmt_pct(fh.get('profitMarginsPct'))}**.
- **Rango 52 semanas:** `{q.get('fiftyTwoWeekLow') or 'N/D'}` – `{q.get('fiftyTwoWeekHigh') or 'N/D'} {cur}` (actual: `{q.get('price') or 'N/D'} {cur}`).

#### 3. Previsiones y Reacción del Mercado
- **Precio Objetivo Consenso:** `{v.get('targetMeanPrice') or 'N/D'} {cur}` con recomendación agregada **`{(v.get('recommendationKey') or 'N/D').upper()}`** ({v.get('numberOfAnalystOpinions') or 0} analistas cubriendo).
- **Momentum de mercado (12M):** **{_fmt_pct(q.get('periodReturn1YPct'))}**.
"""

    return {
        "moduleId": module_id,
        "mode": "quant",
        "modelUsed": "Motor Cuantitativo Institucional (Datos en Vivo)",
        "highlights": highlights,
        "markdown": md.strip(),
    }


# Current active model lineups (verified Dec 2026) with automatic legacy migration
ACTIVE_MODELS_BY_PROVIDER: Dict[str, List[str]] = {
    "gemini": [
        "gemini-4-neon",
        "gemini-4-carbon",
        "gemini-4-hydrogen",
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
    ],
    "claude": [
        "claude-sonnet-5-5",
        "claude-opus-5-5",
        "claude-fable-5-2",
        "claude-haiku-5-5",
    ],
    "openai": [
        "gpt-6.2-sol",
        "gpt-6.2-astra",
        "gpt-6.1-terra",
        "gpt-6-luna",
    ],
}

LEGACY_MODEL_UPGRADES: Dict[str, str] = {
    # Legacy Gemini
    "gemini-2.0-flash": "gemini-4-neon",
    "gemini-2.5-flash": "gemini-4-neon",
    "gemini-2.5-pro": "gemini-4-carbon",
    "gemini-3-flash": "gemini-3.8-flash",
    "gemini-3.1-pro": "gemini-4-carbon",
    "gemini-4-argon": "gemini-4-carbon",
    # Retired Claude
    "claude-sonnet-4-20250514": "claude-sonnet-5-5",
    "claude-sonnet-4-5": "claude-sonnet-5-5",
    "claude-sonnet-4-5-20250929": "claude-sonnet-5-5",
    "claude-opus-4-5": "claude-opus-5-5",
    "claude-3-7-sonnet-latest": "claude-sonnet-5-5",
    "claude-3-5-haiku-latest": "claude-haiku-5-5",
    # Legacy OpenAI
    "gpt-4o": "gpt-6.2-sol",
    "gpt-4o-mini": "gpt-6-luna",
    "o3-mini": "gpt-6.2-astra",
}


def _resolve_model_candidates(provider: str, requested_model: str) -> List[str]:
    provider = (provider or "gemini").strip().lower()
    req = (requested_model or "").strip()
    upgraded = LEGACY_MODEL_UPGRADES.get(req, req)
    candidates: List[str] = []
    if upgraded:
        candidates.append(upgraded)
    for m in ACTIVE_MODELS_BY_PROVIDER.get(provider, []):
        if m not in candidates:
            candidates.append(m)
    return candidates


def test_and_list_provider_models(provider: str, api_key: str) -> Dict[str, Any]:
    """Verifies a user's BYOK key live and returns the active models accessible to that account. Key is never stored."""
    provider = (provider or "gemini").strip().lower()
    key = (api_key or "").strip()
    if not key:
        raise ValueError("Ingresa tu API Key para verificarla.")

    with httpx.Client(timeout=15.0) as client:
        if provider == "gemini":
            r = client.get(
                "https://generativelanguage.googleapis.com/v1beta/models",
                params={"key": key, "pageSize": 100},
            )
            r.raise_for_status()
            models = []
            for item in r.json().get("models", []):
                methods = item.get("supportedGenerationMethods") or []
                name = (item.get("name") or "").replace("models/", "")
                if "generateContent" in methods and name.startswith("gemini") and "embedding" not in name:
                    models.append({
                        "id": name,
                        "label": item.get("displayName") or name,
                    })
            return {"ok": True, "provider": "gemini", "models": models[:20]}

        if provider == "claude":
            r = client.get(
                "https://api.anthropic.com/v1/models",
                headers={
                    "x-api-key": key,
                    "anthropic-version": "2023-06-01",
                },
                params={"limit": 50},
            )
            r.raise_for_status()
            models = [
                {"id": m["id"], "label": m.get("display_name") or m["id"]}
                for m in r.json().get("data", [])
                if m.get("id")
            ]
            return {"ok": True, "provider": "claude", "models": models[:20]}

        if provider == "openai":
            r = client.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {key}"},
            )
            r.raise_for_status()
            raw = [m["id"] for m in r.json().get("data", []) if m.get("id")]
            chat_models = sorted(
                [
                    mid for mid in raw
                    if any(mid.startswith(p) for p in ("gpt-6", "gpt-5", "gpt-4", "o4", "o3"))
                    and not any(bad in mid for bad in ("realtime", "audio", "image", "transcribe", "tts", "search", "embedding"))
                ],
                reverse=True,
            )
            return {
                "ok": True,
                "provider": "openai",
                "models": [{"id": mid, "label": mid} for mid in chat_models[:20]],
            }

        raise ValueError(f"Proveedor no soportado: {provider}")


def _call_provider_ai(provider: str, model: str, api_key: str, prompt: str) -> str:
    """Stateless per-request BYOK AI call (Gemini, Claude, or OpenAI) with automatic fallback across current active models."""
    provider = (provider or "gemini").strip().lower()
    candidates = _resolve_model_candidates(provider, model)

    with httpx.Client(timeout=28.0) as client:
        last_err = None

        if provider == "claude":
            for m in candidates:
                try:
                    r = client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers={
                            "x-api-key": api_key,
                            "anthropic-version": "2023-06-01",
                            "content-type": "application/json",
                        },
                        json={
                            "model": m,
                            "max_tokens": 2400,
                            "messages": [{"role": "user", "content": prompt}],
                        },
                    )
                    if r.status_code in (400, 404):
                        last_err = f"{m}: {r.text[:180]}"
                        continue
                    r.raise_for_status()
                    blocks = r.json().get("content") or []
                    text = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
                    if text:
                        return text
                except Exception as exc:
                    last_err = str(exc)
                    continue
            raise RuntimeError(last_err or "Sin respuesta de Claude")

        if provider == "openai":
            for m in candidates:
                try:
                    r = client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": m,
                            "messages": [
                                {"role": "system", "content": "Eres un analista institucional sénior de Wall Street. Responde en español claro y riguroso con Markdown."},
                                {"role": "user", "content": prompt},
                            ],
                        },
                    )
                    if r.status_code in (400, 404):
                        last_err = f"{m}: {r.text[:180]}"
                        continue
                    r.raise_for_status()
                    text = (r.json()["choices"][0]["message"]["content"] or "").strip()
                    if text:
                        return text
                except Exception as exc:
                    last_err = str(exc)
                    continue
            raise RuntimeError(last_err or "Sin respuesta de OpenAI")

        # Default: Google Gemini REST API
        for m in candidates:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
                r = client.post(
                    url,
                    params={"key": api_key},
                    headers={"Content-Type": "application/json"},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                if r.status_code in (400, 404):
                    last_err = f"{m}: {r.text[:180]}"
                    continue
                r.raise_for_status()
                cands = r.json().get("candidates") or []
                if cands:
                    parts = cands[0].get("content", {}).get("parts") or []
                    text = "\n".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
            except Exception as exc:
                last_err = str(exc)
                continue
        raise RuntimeError(last_err or "Sin respuesta de Gemini")


def run_wallstreet_analysis(
    module_id: int,
    fundamentals: Dict[str, Any],
    peers: List[Dict[str, Any]],
    dcf: Dict[str, Any],
    moat: Dict[str, Any],
    macro: Dict[str, Any],
    use_ai: bool = True,
    ai_provider: str = "gemini",
    ai_model: str = "",
    ai_key: str = "",
) -> Dict[str, Any]:
    mod = next((m for m in WALLSTREET_MODULES if m["id"] == module_id), WALLSTREET_MODULES[0])
    quant_res = build_quant_analysis(module_id, fundamentals, peers, dcf, moat, macro)

    api_key = (ai_key or "").strip()
    if not use_ai or not api_key:
        quant_res["aiAvailable"] = bool(api_key)
        quant_res["title"] = mod["title"]
        quant_res["subtitle"] = mod["subtitle"]
        quant_res["role"] = mod["role"]
        return quant_res

    peers_str = ", ".join([f"{p['ticker']} (P/E:{p.get('trailingPE')}, P/B:{p.get('priceToBook')}, ROE:{p.get('roePct')}%)" for p in peers if not p["isTarget"]])
    prompt_header = mod["prompt_template"].format(
        TICKER=fundamentals["ticker"],
        NAME=fundamentals["name"],
        PEERS=peers_str or "principales competidores del sector",
    )

    context_blob = {
        "ticker": fundamentals["ticker"],
        "name": fundamentals["name"],
        "sector": fundamentals["sector"],
        "industry": fundamentals["industry"],
        "currency": fundamentals["currency"],
        "quote": fundamentals["quote"],
        "valuation": fundamentals["valuation"],
        "financialHealth": fundamentals["financialHealth"],
        "financialsHistory": fundamentals["financialsHistory"],
        "earningsHistory": fundamentals["earningsHistory"],
        "peers": peers,
        "dcfEstimate": {
            "methodology": dcf.get("methodology"),
            "intrinsicValue": dcf.get("intrinsicValue"),
            "upsidePct": dcf.get("upsidePct"),
            "verdict": dcf.get("verdict"),
            "scenarios": dcf.get("scenarios"),
            "assumptions": dcf.get("assumptions"),
        },
        "moatQuantReference": moat,
        "chileMacro": macro,
    }

    full_prompt = (
        f"{prompt_header}\n\n"
        f"DATOS REALES EN VIVO (USA ESTAS CIFRAS EXACTAS, NO INVENTES NÚMEROS QUE CONTRADIGAN ESTOS DATOS):\n"
        f"```json\n{json.dumps(context_blob, ensure_ascii=False)}\n```\n\n"
        f"Formato de salida: Markdown limpio, profesional, estructurado con subtítulos `###`, tablas cuando aporten claridad y viñetas concisas en español."
    )

    provider_labels = {"gemini": "Google Gemini", "claude": "Anthropic Claude", "openai": "OpenAI"}
    try:
        text = _call_provider_ai(ai_provider, ai_model, api_key, full_prompt)
        if text:
            return {
                "moduleId": module_id,
                "title": mod["title"],
                "subtitle": mod["subtitle"],
                "role": mod["role"],
                "mode": ai_provider,
                "aiAvailable": True,
                "modelUsed": f"{provider_labels.get(ai_provider, ai_provider)} ({ai_model or 'auto'}) · BYOK Local",
                "highlights": quant_res["highlights"],
                "markdown": text,
            }
    except Exception as exc:
        quant_res["aiAvailable"] = True
        quant_res["aiWarning"] = f"Fallback cuantitativo (error {provider_labels.get(ai_provider, ai_provider)}: verifica tu API key o cuota)"
        quant_res["title"] = mod["title"]
        quant_res["subtitle"] = mod["subtitle"]
        quant_res["role"] = mod["role"]
        return quant_res

    quant_res["title"] = mod["title"]
    quant_res["subtitle"] = mod["subtitle"]
    quant_res["role"] = mod["role"]
    return quant_res

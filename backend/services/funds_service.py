import time
import httpx
from typing import List, Dict, Any, Optional

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

PROVIDERS = [
    {"id": 17, "bank": "Santander", "agf": "Santander Asset Management S.A. AGF"},
    {"id": 8, "bank": "BICE", "agf": "BICE Inversiones Administradora General de Fondos S.A."},
]

# In-memory cache (works seamlessly on both local uvicorn and Vercel serverless warm instances)
_FUNDS_CACHE: Dict[str, Any] = {"ts": 0.0, "data": []}


def classify_fund(name: str, category_raw: str) -> Dict[str, Any]:
    u = name.upper()
    is_intl_kw = any(k in u for k in [
        "INTERNACIONAL", "GLOBAL", "ESTADOS UNIDOS", "EE.UU", "USA", "EUROPA", "ASIA",
        "CHINA", "JAPON", "JAPÓN", "EMERGENTE", "LATAM", "LATINOAM", "BRASIL", "MÉXICO",
        "MEXICO", "WORLD", "S&P", "NASDAQ", "TECNOLOG", "DOLAR", "DÓLAR", "USD",
    ])
    if any(k in u for k in ["DOLAR", "DÓLAR", "USD"]):
        currency = "USD"
    elif is_intl_kw:
        currency = "CLP/USD"
    elif "UF" in u or "REAJUSTABLE" in u or "INFLACION" in u or "INFLACIÓN" in u:
        currency = "UF"
    else:
        currency = "CLP"

    if any(k in u for k in [
        "MONEY MARKET", "MERCADO MONETARIO", "MONETARIO", "OVERNIGHT", "LIQUIDEZ",
        "TESORERIA", "TESORERÍA", "CUENTA VISTA", "VISTA", "AHORRO", "SUPER AHORRO",
        "CORTO PLAZO", "DISPONIBLE", "EFECTIVO", "PESO", "CASH",
    ]):
        asset_class = "Money Market / Corto Plazo"
        risk_level = 1
        tac_range = [0.45, 1.15]
        liquidity = "T+0 / T+1 hábil"
        benchmark = "TPM Banco Central Chile"
    elif any(k in u for k in ["ESTRUCTURAD", "GARANTIZAD", "OBJETIVO", "VENCIMIENTO"]):
        asset_class = "Estructurado / A Plazo"
        risk_level = 2
        tac_range = [0.60, 1.50]
        liquidity = "Al vencimiento (rescate con comisión)"
        benchmark = "Depósito a Plazo / Bono Tesorería"
    elif any(k in u for k in ["ACCION", "ACCIÓN", "RENTA VARIABLE", "EQUITY", "SMALL CAP", "MID CAP", "SELECTA", "DIVIDENDO"]):
        # Check INTERNATIONAL before CHILE/LOCAL (fixes "NACIONAL" inside "INTERNACIONAL" bug!)
        if is_intl_kw:
            asset_class = "Renta Variable Internacional"
            risk_level = 7
            tac_range = [1.60, 4.20]
            liquidity = "T+3 a T+5 hábiles"
            benchmark = "S&P 500 / MSCI World"
        elif any(k in u for k in ["CHILE", "CHILEN", "IPSA", "LOCAL"]):
            asset_class = "Renta Variable Chile"
            risk_level = 6
            tac_range = [1.50, 3.80]
            liquidity = "T+2 a T+3 hábiles"
            benchmark = "S&P IPSA / ECH"
        else:
            asset_class = "Renta Variable Internacional"
            risk_level = 7
            tac_range = [1.60, 4.20]
            liquidity = "T+3 a T+5 hábiles"
            benchmark = "MSCI World / Global Equity"
    elif any(k in u for k in ["BALANCEAD", "GESTION ACTIVA", "GESTIÓN ACTIVA", "MODERAD", "CONSERVAD", "AGRESIV", "DINAMIC", "DINÁMIC", "ESTRATEGIA", "MULTIACTIVO", "CARTERA", "PERFIL", "GO "]):
        asset_class = "Balanceado / Multiactivo"
        risk_level = 4
        tac_range = [1.20, 2.95]
        liquidity = "T+2 a T+3 hábiles"
        benchmark = "60/40 Renta Fija + Acciones"
    elif any(k in u for k in ["DEUDA", "RENTA", "BONO", "CORPORATIV", "LARGO PLAZO", "MEDIANO PLAZO", "HIGH YIELD", "CREDITO", "CRÉDITO", "INFLACION", "INFLACIÓN", "UF", "PAGARE", "PAGARÉ"]):
        if is_intl_kw or "HIGH YIELD" in u:
            asset_class = "Renta Fija Internacional"
            risk_level = 3
            tac_range = [0.95, 2.20]
            liquidity = "T+2 a T+4 hábiles"
            benchmark = "Bloomberg Global / LatAm Aggregate"
        else:
            asset_class = "Renta Fija Nacional"
            risk_level = 2
            tac_range = [0.75, 1.85]
            liquidity = "T+1 a T+2 hábiles"
            benchmark = "Bonos BCU / LVA Renta Fija Chile"
    elif is_intl_kw:
        asset_class = "Renta Variable Internacional"
        risk_level = 7
        tac_range = [1.50, 3.90]
        liquidity = "T+3 a T+5 hábiles"
        benchmark = "S&P 500 / MSCI World"
    else:
        asset_class = "Fondo de Inversión / Alternativo" if category_raw == "investment_fund" else "Otro / Especializado"
        risk_level = 5
        tac_range = [1.10, 2.80]
        liquidity = "Según Reglamento Interno"
        benchmark = "Benchmark Especializado"

    return {
        "assetClass": asset_class,
        "riskLevel": risk_level,
        "currency": currency,
        "typicalTacMin": tac_range[0],
        "typicalTacMax": tac_range[1],
        "liquidity": liquidity,
        "benchmark": benchmark,
    }


def fetch_bank_funds(force_refresh: bool = False) -> List[Dict[str, Any]]:
    now = time.time()
    if not force_refresh and _FUNDS_CACHE["data"] and (now - _FUNDS_CACHE["ts"]) < 3600 * 6:
        return _FUNDS_CACHE["data"]

    funds: List[Dict[str, Any]] = []
    with httpx.Client(timeout=18.0, headers={"User-Agent": USER_AGENT}) as client:
        for prov in PROVIDERS:
            try:
                r = client.get(f"https://fintual.cl/api/asset_providers/{prov['id']}/conceptual_assets")
                if r.status_code != 200:
                    continue
                for item in r.json().get("data", []):
                    attr = item.get("attributes", {})
                    name = (attr.get("name") or "").strip()
                    run = (attr.get("run") or "").strip()
                    run_digits = run.split("-")[0] if "-" in run else run
                    cat_raw = attr.get("category") or "mutual_fund"
                    meta = classify_fund(name, cat_raw)
                    cmf_url = (
                        f"https://www.cmfchile.cl/institucional/mercados/entidad.php"
                        f"?mercado=V&rut={run_digits}&tipoentidad=RGFMU&vig=VI&control=svs&pestania=1"
                        if run_digits.isdigit()
                        else "https://www.cmfchile.cl"
                    )
                    funds.append({
                        "id": str(item.get("id")),
                        "bank": prov["bank"],
                        "agf": prov["agf"],
                        "name": name,
                        "run": run,
                        "symbol": attr.get("symbol") or "",
                        "categoryRaw": cat_raw,
                        "fundType": "Fondo Mutuo" if cat_raw == "mutual_fund" else "Fondo de Inversión",
                        "cmfUrl": cmf_url,
                        "source": "CMF Chile (Registro Público)",
                        **meta,
                    })
            except Exception:
                continue

    if funds:
        funds.sort(key=lambda x: (x["bank"], x["assetClass"], x["name"]))
        _FUNDS_CACHE["ts"] = now
        _FUNDS_CACHE["data"] = funds
    return funds


def evaluate_fund_institutional(
    fund: Dict[str, Any],
    macro: Dict[str, Any],
    investment_clp: float = 10_000_000,
    horizon_years: int = 5,
    custom_tac_pct: Optional[float] = None,
    expected_gross_return_pct: Optional[float] = None,
) -> Dict[str, Any]:
    tpm = float(macro.get("tpm", {}).get("valor") or 4.5)
    uf = float(macro.get("uf", {}).get("valor") or 41446.78)
    dolar = float(macro.get("dolar", {}).get("valor") or 1034.97)

    tac = custom_tac_pct if custom_tac_pct is not None else round((fund["typicalTacMin"] + fund["typicalTacMax"]) / 2, 2)

    default_gross = {
        "Money Market / Corto Plazo": round(tpm + 0.3, 2),
        "Renta Fija Nacional": round(tpm + 1.4, 2),
        "Renta Fija Internacional": round(tpm + 1.8, 2),
        "Estructurado / A Plazo": round(tpm + 0.8, 2),
        "Balanceado / Multiactivo": 8.5,
        "Renta Variable Chile": 10.5,
        "Renta Variable Internacional": 11.2,
    }.get(fund["assetClass"], 8.0)

    gross_ret = expected_gross_return_pct if expected_gross_return_pct is not None else default_gross
    net_ret = max(gross_ret - tac, -5.0)
    low_fee_tac = 0.45

    projection = []
    for yr in range(0, horizon_years + 1):
        val_gross = investment_clp * ((1 + gross_ret / 100.0) ** yr)
        val_net = investment_clp * ((1 + net_ret / 100.0) ** yr)
        val_low_fee = investment_clp * ((1 + (gross_ret - low_fee_tac) / 100.0) ** yr)
        projection.append({
            "year": yr,
            "grossCLP": round(val_gross),
            "netCLP": round(val_net),
            "lowFeeBenchmarkCLP": round(val_low_fee),
            "feeDragCLP": round(val_gross - val_net),
        })

    total_fee_drag = projection[-1]["feeDragCLP"]
    fee_share_of_profit = (
        round((total_fee_drag / max(projection[-1]["grossCLP"] - investment_clp, 1)) * 100, 1)
        if projection[-1]["grossCLP"] > investment_clp
        else 0.0
    )

    ac = fund["assetClass"]
    if ac == "Money Market / Corto Plazo":
        macro_impact = f"Con la TPM actual en {tpm}%, este fondo captura rendimiento cercano a la tasa interbancaria con mínima volatilidad. Si la TAC supera 1,0% en serie retail, consume más del {round(100/max(tpm,1), 1)}% del retorno anual."
    elif ac == "Renta Fija Nacional":
        macro_impact = f"Con UF en ${uf:,.2f} y TPM en {tpm}%, los fondos de deuda en UF protegen poder adquisitivo y ganan plusvalía cuando el Banco Central recorta tasas."
    elif "Internacional" in ac:
        macro_impact = f"Expuesto al tipo de cambio USD/CLP (${dolar:,.2f}) salvo cobertura cambiaria. Actúa como diversificador natural frente al riesgo local."
    elif ac == "Renta Variable Chile":
        macro_impact = f"Correlacionado al S&P IPSA, ciclo del cobre/litio y tasas locales (TPM {tpm}%)."
    else:
        macro_impact = f"Vehículo diversificado sensible al ciclo de tasas (TPM {tpm}%), inflación (UF ${uf:,.2f}) y apetito global por riesgo."

    if tac >= 2.2:
        fee_verdict = "Comisión alta — Evaluar serie digital/patrimonial, APV o ETF equivalente"
        score = 6.2
    elif tac >= 1.3:
        fee_verdict = "Comisión moderada — Revisar acceso a Serie Preferente / Inversionista / APV"
        score = 7.5
    else:
        fee_verdict = "Comisión competitiva — Estructura de costos eficiente para su categoría"
        score = 8.6

    return {
        "fund": fund,
        "assumptions": {
            "investmentCLP": investment_clp,
            "horizonYears": horizon_years,
            "tacPct": tac,
            "expectedGrossReturnPct": gross_ret,
            "expectedNetReturnPct": round(net_ret, 2),
            "tpmPct": tpm,
            "ufCLP": uf,
            "usdCLP": dolar,
        },
        "metrics": {
            "finalNetCLP": projection[-1]["netCLP"],
            "finalGrossCLP": projection[-1]["grossCLP"],
            "totalFeeDragCLP": total_fee_drag,
            "feeShareOfGrossProfitPct": fee_share_of_profit,
            "efficiencyScore": score,
            "feeVerdict": fee_verdict,
        },
        "macroAnalysis": macro_impact,
        "checklist": [
            f"Verificar serie exacta en {fund['bank']}: series digitales, inversionista o APV suelen cobrar 40%–65% menos TAC.",
            f"Revisar plazo mínimo de permanencia y comisión de rescate en el Reglamento Interno CMF (RUN {fund['run']}).",
            "Evaluar beneficio tributario 108 LIR / 107 LIR o régimen APV (A o B) según tramo tributario.",
            f"Comparar rentabilidad neta a 12M y 36M frente a su par directo en {'BICE Inversiones' if fund['bank'] == 'Santander' else 'Santander Asset Management'}.",
        ],
        "projection": projection,
    }

import time
import math
from concurrent.futures import ThreadPoolExecutor
import httpx
from typing import Dict, Any, List, Optional

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

# Curated stock universe relevant to Banco Santander Chile & Banco BICE clients
FEATURED_STOCKS: List[Dict[str, Any]] = [
    # Protagonistas Bancarios
    {"ticker": "BSANTANDER.SN", "name": "Banco Santander-Chile", "market": "Bolsa de Santiago", "sector": "Banca", "bank_group": "Santander", "peers": ["BICE.SN", "CHILE.SN", "BCI.SN", "ITAUCL.SN"]},
    {"ticker": "BICE.SN", "name": "BICECORP S.A. (Banco BICE)", "market": "Bolsa de Santiago", "sector": "Banca & Inversiones", "bank_group": "BICE", "peers": ["BSANTANDER.SN", "CHILE.SN", "BCI.SN", "ITAUCL.SN"]},
    {"ticker": "BSAC", "name": "Banco Santander-Chile (ADR NYSE)", "market": "NYSE (USD)", "sector": "Banca", "bank_group": "Santander", "peers": ["BCH", "ITUB", "SAN", "BAP"]},
    {"ticker": "SAN", "name": "Banco Santander S.A. (Global)", "market": "NYSE (USD)", "sector": "Banca Global", "bank_group": "Santander", "peers": ["BBVA", "BCS", "ING", "UBS"]},
    # Banca Chilena Comparable
    {"ticker": "CHILE.SN", "name": "Banco de Chile", "market": "Bolsa de Santiago", "sector": "Banca", "bank_group": "IPSA", "peers": ["BSANTANDER.SN", "BICE.SN", "BCI.SN", "ITAUCL.SN"]},
    {"ticker": "BCI.SN", "name": "Banco de Crédito e Inversiones (BCI)", "market": "Bolsa de Santiago", "sector": "Banca", "bank_group": "IPSA", "peers": ["BSANTANDER.SN", "BICE.SN", "CHILE.SN", "ITAUCL.SN"]},
    {"ticker": "ITAUCL.SN", "name": "Banco Itaú Chile", "market": "Bolsa de Santiago", "sector": "Banca", "bank_group": "IPSA", "peers": ["BSANTANDER.SN", "BICE.SN", "CHILE.SN", "BCI.SN"]},
    # Principales Acciones IPSA (operables en Santander Corredores & BICE Inversiones)
    {"ticker": "SQM-B.SN", "name": "SQM Serie B (Litio & Nutrientes)", "market": "Bolsa de Santiago", "sector": "Minería / Litio", "bank_group": "IPSA", "peers": ["ALB", "COPEC.SN", "CAP.SN"]},
    {"ticker": "COPEC.SN", "name": "Empresas Copec S.A.", "market": "Bolsa de Santiago", "sector": "Energía & Forestal", "bank_group": "IPSA", "peers": ["CMPC.SN", "ENELAM.SN", "SQM-B.SN"]},
    {"ticker": "FALABELLA.SN", "name": "Falabella S.A.", "market": "Bolsa de Santiago", "sector": "Retail & Financiero", "bank_group": "IPSA", "peers": ["CENCOSUD.SN", "PARAUCO.SN", "RIPLEY.SN"]},
    {"ticker": "CENCOSUD.SN", "name": "Cencosud S.A.", "market": "Bolsa de Santiago", "sector": "Retail & Supermercados", "bank_group": "IPSA", "peers": ["FALABELLA.SN", "PARAUCO.SN", "CCU.SN"]},
    {"ticker": "CMPC.SN", "name": "Empresas CMPC S.A.", "market": "Bolsa de Santiago", "sector": "Celulosa & Forestal", "bank_group": "IPSA", "peers": ["COPEC.SN", "CAP.SN", "SUZ"]},
    {"ticker": "ENELAM.SN", "name": "Enel Américas S.A.", "market": "Bolsa de Santiago", "sector": "Utilities / Energía", "bank_group": "IPSA", "peers": ["ENELCHILE.SN", "COLBUN.SN", "ECL.SN"]},
    {"ticker": "LTM.SN", "name": "LATAM Airlines Group", "market": "Bolsa de Santiago", "sector": "Aerolíneas", "bank_group": "IPSA", "peers": ["DAL", "UAL", "CPA"]},
    {"ticker": "PARAUCO.SN", "name": "Parque Arauco S.A.", "market": "Bolsa de Santiago", "sector": "Inmobiliaria / Malls", "bank_group": "IPSA", "peers": ["MALLPLAZA.SN", "CENCOSUD.SN", "FALABELLA.SN"]},
    {"ticker": "VAPORES.SN", "name": "CSAV (Vapores)", "market": "Bolsa de Santiago", "sector": "Naviera / Logística", "bank_group": "IPSA", "peers": ["ZIM", "COPEC.SN", "LTM.SN"]},
    # Acciones & ETFs Internacionales (vía Corredoras Santander / BICE)
    {"ticker": "NVDA", "name": "NVIDIA Corporation", "market": "NASDAQ (USD)", "sector": "Semiconductores / IA", "bank_group": "Global", "peers": ["AMD", "AVGO", "MSFT", "TSM"]},
    {"ticker": "AAPL", "name": "Apple Inc.", "market": "NASDAQ (USD)", "sector": "Tecnología", "bank_group": "Global", "peers": ["MSFT", "GOOGL", "AMZN", "META"]},
    {"ticker": "MSFT", "name": "Microsoft Corporation", "market": "NASDAQ (USD)", "sector": "Software & Cloud IA", "bank_group": "Global", "peers": ["AAPL", "GOOGL", "AMZN", "ORCL"]},
    {"ticker": "GOOGL", "name": "Alphabet Inc.", "market": "NASDAQ (USD)", "sector": "Tecnología & IA", "bank_group": "Global", "peers": ["MSFT", "META", "AMZN", "AAPL"]},
    {"ticker": "MELI", "name": "MercadoLibre Inc.", "market": "NASDAQ (USD)", "sector": "E-commerce & Fintech LatAm", "bank_group": "Global", "peers": ["NU", "AMZN", "SE"]},
    {"ticker": "SPY", "name": "SPDR S&P 500 ETF Trust", "market": "NYSE Arca (USD)", "sector": "ETF Índice EE.UU.", "bank_group": "Global", "peers": ["QQQ", "VOO", "ECH"]},
    {"ticker": "ECH", "name": "iShares MSCI Chile ETF", "market": "CBOE (USD)", "sector": "ETF Mercado Chile", "bank_group": "Global", "peers": ["SPY", "EWZ", "ILF"]},
]


class YahooSession:
    """Maintains Yahoo Finance cookie + crumb with short TTL caching."""

    def __init__(self) -> None:
        self._client = httpx.Client(
            timeout=15.0,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )
        self._crumb: Optional[str] = None
        self._crumb_ts: float = 0.0
        self._cache: Dict[str, Any] = {}

    def _ensure_crumb(self) -> Optional[str]:
        now = time.time()
        if self._crumb and (now - self._crumb_ts) < 1200:
            return self._crumb
        try:
            self._client.get("https://fc.yahoo.com")
            r = self._client.get("https://query2.finance.yahoo.com/v1/test/getcrumb")
            if r.status_code == 200 and r.text.strip():
                self._crumb = r.text.strip()
                self._crumb_ts = now
                return self._crumb
        except Exception:
            pass
        return None

    def _get_cached(self, key: str, ttl: int) -> Optional[Any]:
        item = self._cache.get(key)
        if item and (time.time() - item["ts"]) < ttl:
            return item["data"]
        return None

    def _set_cached(self, key: str, data: Any) -> Any:
        self._cache[key] = {"ts": time.time(), "data": data}
        return data

    def get_chart(self, ticker: str, range_str: str = "1y", interval: str = "1wk") -> Dict[str, Any]:
        ticker = ticker.strip().upper()
        cache_key = f"chart:{ticker}:{range_str}:{interval}"
        cached = self._get_cached(cache_key, 180)
        if cached:
            return cached

        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        r = self._client.get(url, params={"range": range_str, "interval": interval})
        r.raise_for_status()
        payload = r.json()
        res_list = payload.get("chart", {}).get("result") or []
        if not res_list:
            raise ValueError(f"Ticker {ticker} no encontrado en Yahoo Finance")
        res = res_list[0]
        meta = res.get("meta", {})
        timestamps = res.get("timestamp") or []
        quote = (res.get("indicators", {}).get("quote") or [{}])[0]
        closes = quote.get("close") or []
        volumes = quote.get("volume") or []

        series = []
        for ts, cl, vol in zip(timestamps, closes, volumes):
            if cl is not None and not math.isnan(cl):
                series.append({
                    "timestamp": ts,
                    "date": time.strftime("%Y-%m-%d", time.gmtime(ts)),
                    "close": round(float(cl), 4),
                    "volume": int(vol) if vol else 0,
                })

        price = meta.get("regularMarketPrice")
        # True 1D previousClose: prefer regularMarketPreviousClose/previousClose over period-start chartPreviousClose
        prev_close = meta.get("regularMarketPreviousClose") or meta.get("previousClose")
        if prev_close is None and interval == "1d" and len(series) >= 2:
            prev_close = series[-2]["close"]
        if prev_close is None:
            prev_close = meta.get("chartPreviousClose")
        change_pct = None
        if price is not None and prev_close:
            val_chg = round(((price - prev_close) / prev_close) * 100.0, 2)
            change_pct = 0.0 if abs(val_chg) < 0.005 else val_chg

        # Period return from series start to end
        period_return_pct = None
        if len(series) >= 2 and series[0]["close"] > 0:
            period_return_pct = round(((series[-1]["close"] - series[0]["close"]) / series[0]["close"]) * 100.0, 2)

        # Annualized volatility estimate from series
        volatility_pct = None
        if len(series) >= 10:
            rets = []
            for i in range(1, len(series)):
                if series[i - 1]["close"] > 0:
                    rets.append(math.log(series[i]["close"] / series[i - 1]["close"]))
            if len(rets) > 2:
                mean_r = sum(rets) / len(rets)
                var_r = sum((x - mean_r) ** 2 for x in rets) / (len(rets) - 1)
                periods_per_yr = 52 if interval == "1wk" else (252 if interval == "1d" else 12)
                volatility_pct = round(math.sqrt(var_r * periods_per_yr) * 100.0, 2)

        # Max drawdown
        max_drawdown_pct = None
        if series:
            peak = series[0]["close"]
            max_dd = 0.0
            for pt in series:
                if pt["close"] > peak:
                    peak = pt["close"]
                dd = (pt["close"] - peak) / peak if peak > 0 else 0.0
                if dd < max_dd:
                    max_dd = dd
            max_drawdown_pct = round(max_dd * 100.0, 2)

        out = {
            "ticker": ticker,
            "name": meta.get("longName") or meta.get("shortName") or ticker,
            "exchange": meta.get("fullExchangeName") or meta.get("exchangeName") or "",
            "currency": meta.get("currency") or "USD",
            "price": price,
            "previousClose": prev_close,
            "changePct": change_pct,
            "fiftyTwoWeekHigh": meta.get("fiftyTwoWeekHigh"),
            "fiftyTwoWeekLow": meta.get("fiftyTwoWeekLow"),
            "periodReturnPct": period_return_pct,
            "volatilityPct": volatility_pct,
            "maxDrawdownPct": max_drawdown_pct,
            "series": series,
        }
        return self._set_cached(cache_key, out)

    def get_fundamentals(self, ticker: str) -> Dict[str, Any]:
        ticker = ticker.strip().upper()
        cache_key = f"fund:{ticker}"
        cached = self._get_cached(cache_key, 600)
        if cached:
            return cached

        crumb = self._ensure_crumb()
        modules = ",".join([
            "price",
            "summaryDetail",
            "financialData",
            "defaultKeyStatistics",
            "assetProfile",
            "incomeStatementHistory",
            "balanceSheetHistory",
            "cashflowStatementHistory",
            "earningsHistory",
            "earningsTrend",
            "recommendationTrend",
        ])

        raw_res: Dict[str, Any] = {}
        if crumb:
            try:
                url = f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{ticker}"
                r = self._client.get(url, params={"modules": modules, "crumb": crumb})
                if r.status_code == 401:
                    self._crumb = None
                    crumb = self._ensure_crumb()
                    if crumb:
                        r = self._client.get(url, params={"modules": modules, "crumb": crumb})
                if r.status_code == 200:
                    results = r.json().get("quoteSummary", {}).get("result") or []
                    if results:
                        raw_res = results[0]
            except Exception:
                raw_res = {}

        # Always fetch chart as reliable live quote + 1y stats
        chart = {}
        try:
            chart = self.get_chart(ticker, range_str="1y", interval="1wk")
        except Exception:
            pass

        def gv(d: Any, key: str, default: Any = None) -> Any:
            if not isinstance(d, dict):
                return default
            val = d.get(key)
            if isinstance(val, dict):
                return val["raw"] if "raw" in val else default
            return val if val is not None else default

        price_m = raw_res.get("price", {})
        sd = raw_res.get("summaryDetail", {})
        fd = raw_res.get("financialData", {})
        ks = raw_res.get("defaultKeyStatistics", {})
        prof = raw_res.get("assetProfile", {})

        # Parse multi-year statements cleanly
        inc_stmts = (raw_res.get("incomeStatementHistory", {}).get("incomeStatementHistory") or [])
        bal_stmts = (raw_res.get("balanceSheetHistory", {}).get("balanceSheetStatements") or [])
        cf_stmts = (raw_res.get("cashflowStatementHistory", {}).get("cashflowStatements") or [])

        by_year: Dict[str, Dict[str, Any]] = {}
        for st in inc_stmts:
            yr = (st.get("endDate", {}).get("fmt") or "")[:4]
            if not yr:
                continue
            by_year.setdefault(yr, {"year": yr})
            rev = gv(st, "totalRevenue")
            net_inc = gv(st, "netIncome")
            op_inc = gv(st, "operatingIncome")
            gross = gv(st, "grossProfit")
            by_year[yr].update({
                "revenue": rev,
                "grossProfit": gross,
                "operatingIncome": op_inc,
                "netIncome": net_inc,
                "netMarginPct": round((net_inc / rev) * 100, 2) if (rev and net_inc is not None and rev != 0) else None,
                "operatingMarginPct": round((op_inc / rev) * 100, 2) if (rev and op_inc is not None and rev != 0) else None,
            })

        for st in bal_stmts:
            yr = (st.get("endDate", {}).get("fmt") or "")[:4]
            if not yr:
                continue
            by_year.setdefault(yr, {"year": yr})
            assets = gv(st, "totalAssets")
            liab = gv(st, "totalLiab")
            equity = gv(st, "totalStockholderEquity")
            debt = gv(st, "longTermDebt") or gv(st, "shortLongTermDebt")
            cash = gv(st, "cash")
            by_year[yr].update({
                "totalAssets": assets,
                "totalLiabilities": liab,
                "stockholderEquity": equity,
                "totalDebt": debt,
                "cash": cash,
                "roePct": round((by_year[yr]["netIncome"] / equity) * 100, 2)
                if (by_year[yr].get("netIncome") is not None and equity and equity != 0)
                else None,
            })

        for st in cf_stmts:
            yr = (st.get("endDate", {}).get("fmt") or "")[:4]
            if not yr:
                continue
            by_year.setdefault(yr, {"year": yr})
            op_cf = gv(st, "totalCashFromOperatingActivities")
            capex = gv(st, "capitalExpenditures")
            fcf = (op_cf + capex) if (op_cf is not None and capex is not None) else op_cf
            by_year[yr].update({
                "operatingCashflow": op_cf,
                "capex": capex,
                "freeCashflow": fcf,
            })

        financials_history = sorted(by_year.values(), key=lambda x: x["year"])

        # Earnings history (filter split-distorted anomalies like BICE.SN +165,603% surprise)
        earnings_hist = []
        for eh in (raw_res.get("earningsHistory", {}).get("history") or []):
            eps_act = gv(eh, "epsActual")
            eps_est = gv(eh, "epsEstimate")
            surp_raw = gv(eh, "surprisePercent")
            surp_pct = round(surp_raw * 100, 2) if surp_raw is not None else None
            # Drop unadjusted stock-split mismatch rows (e.g. actual 960.9 vs estimate 0.58)
            if surp_pct is not None and abs(surp_pct) > 150.0:
                continue
            if eps_act is not None and eps_est is not None and eps_est > 0 and (eps_act / eps_est > 4.0 or eps_act / eps_est < 0.2):
                continue
            earnings_hist.append({
                "quarter": eh.get("quarter", {}).get("fmt"),
                "epsActual": eps_act,
                "epsEstimate": eps_est,
                "epsDifference": gv(eh, "epsDifference"),
                "surprisePct": surp_pct,
            })

        # Recommendation trend
        rec_trend = (raw_res.get("recommendationTrend", {}).get("trend") or [])
        latest_rec = rec_trend[0] if rec_trend else {}

        current_price = gv(fd, "currentPrice") or gv(price_m, "regularMarketPrice") or chart.get("price")
        if current_price is None:
            raise ValueError(f"Ticker {ticker} no encontrado o sin cotización activa")

        currency = gv(price_m, "currency") or chart.get("currency") or "USD"
        financial_currency = fd.get("financialCurrency") or currency
        fx_to_quote = 1.0
        if currency == "CLP" and financial_currency == "USD":
            macro = self.get_chile_macro()
            fx_to_quote = float(macro.get("dolar", {}).get("valor") or 1035.0)
        elif currency == "USD" and financial_currency == "CLP":
            macro = self.get_chile_macro()
            fx_to_quote = 1.0 / float(macro.get("dolar", {}).get("valor") or 1035.0)

        raw_pe = gv(sd, "trailingPE")
        raw_eps = gv(ks, "trailingEps")
        raw_pb = gv(ks, "priceToBook")
        raw_ps = gv(sd, "priceToSalesTrailing12Months")
        raw_ev_ebitda = gv(ks, "enterpriseToEbitda")
        raw_roe = gv(fd, "returnOnEquity")

        # Fix Yahoo Finance currency mismatch on Chilean USD-reporting exporters/airlines (SQM-B.SN, COPEC.SN, CMPC.SN, LTM.SN, VAPORES.SN)
        if fx_to_quote > 100:
            if raw_pb is not None and raw_pb > 40:
                raw_pb = round(raw_pb / fx_to_quote, 2)
            if raw_ps is not None and raw_ps > 40:
                raw_ps = round(raw_ps / fx_to_quote, 2)
            if raw_ev_ebitda is not None and raw_ev_ebitda > 100:
                raw_ev_ebitda = round(raw_ev_ebitda / fx_to_quote, 2)

        # Guard against unadjusted stock-split EPS artifacts in Yahoo Finance (e.g., BICE.SN)
        if raw_pe is not None and raw_pe < 2.5 and raw_pb and raw_roe and raw_pb > 0 and raw_roe > 0.01:
            implied_pe = raw_pb / raw_roe
            if 3.0 <= implied_pe <= 60.0:
                raw_pe = round(implied_pe, 2)
                if current_price and current_price > 0:
                    raw_eps = round(current_price / raw_pe, 2)

        chg_raw = gv(price_m, "regularMarketChangePercent")
        if chg_raw is not None:
            chg_pct = round(chg_raw * 100, 2)
            chg_pct = 0.0 if abs(chg_pct) < 0.005 else chg_pct
        else:
            chg_pct = chart.get("changePct")

        out = {
            "ticker": ticker,
            "name": gv(price_m, "longName") or gv(price_m, "shortName") or chart.get("name") or ticker,
            "exchange": gv(price_m, "exchangeName") or chart.get("exchange") or "",
            "currency": currency,
            "financialCurrency": financial_currency,
            "fxToQuote": round(fx_to_quote, 4),
            "sector": prof.get("sector") or self._fallback_sector(ticker),
            "industry": prof.get("industry") or "",
            "country": prof.get("country") or ("Chile" if ticker.endswith(".SN") else ""),
            "website": prof.get("website") or "",
            "employees": prof.get("fullTimeEmployees"),
            "summary": prof.get("longBusinessSummary") or "",
            "quote": {
                "price": current_price,
                "changePct": chg_pct,
                "marketCap": gv(sd, "marketCap") or gv(price_m, "marketCap"),
                "fiftyTwoWeekHigh": gv(sd, "fiftyTwoWeekHigh") or chart.get("fiftyTwoWeekHigh"),
                "fiftyTwoWeekLow": gv(sd, "fiftyTwoWeekLow") or chart.get("fiftyTwoWeekLow"),
                "beta": gv(sd, "beta") or gv(ks, "beta"),
                "dividendYieldPct": round(gv(sd, "dividendYield", 0) * 100, 2)
                if gv(sd, "dividendYield") is not None
                else None,
                "periodReturn1YPct": chart.get("periodReturnPct"),
                "volatilityPct": chart.get("volatilityPct"),
                "maxDrawdownPct": chart.get("maxDrawdownPct"),
            },
            "valuation": {
                "trailingPE": raw_pe,
                "forwardPE": gv(sd, "forwardPE") or gv(ks, "forwardPE"),
                "priceToBook": raw_pb,
                "enterpriseToEbitda": raw_ev_ebitda,
                "priceToSales": raw_ps,
                "pegRatio": gv(ks, "pegRatio"),
                "trailingEps": raw_eps,
                "forwardEps": gv(ks, "forwardEps"),
                "sharesOutstanding": gv(ks, "sharesOutstanding"),
                "targetMeanPrice": gv(fd, "targetMeanPrice"),
                "targetHighPrice": gv(fd, "targetHighPrice"),
                "targetLowPrice": gv(fd, "targetLowPrice"),
                "recommendationKey": fd.get("recommendationKey"),
                "numberOfAnalystOpinions": gv(fd, "numberOfAnalystOpinions"),
            },
            "financialHealth": {
                "totalRevenue": gv(fd, "totalRevenue"),
                "revenueGrowthPct": round(gv(fd, "revenueGrowth", 0) * 100, 2) if gv(fd, "revenueGrowth") is not None else None,
                "earningsGrowthPct": round(gv(fd, "earningsGrowth", 0) * 100, 2) if gv(fd, "earningsGrowth") is not None else None,
                "grossMarginsPct": round(gv(fd, "grossMargins", 0) * 100, 2) if gv(fd, "grossMargins") is not None else None,
                "operatingMarginsPct": round(gv(fd, "operatingMargins", 0) * 100, 2) if gv(fd, "operatingMargins") is not None else None,
                "profitMarginsPct": round(gv(fd, "profitMargins", 0) * 100, 2) if gv(fd, "profitMargins") is not None else None,
                "returnOnEquityPct": round(gv(fd, "returnOnEquity", 0) * 100, 2) if gv(fd, "returnOnEquity") is not None else None,
                "returnOnAssetsPct": round(gv(fd, "returnOnAssets", 0) * 100, 2) if gv(fd, "returnOnAssets") is not None else None,
                "freeCashflow": gv(fd, "freeCashflow"),
                "operatingCashflow": gv(fd, "operatingCashflow"),
                "totalCash": gv(fd, "totalCash"),
                "totalDebt": gv(fd, "totalDebt"),
                "debtToEquity": gv(fd, "debtToEquity"),
                "currentRatio": gv(fd, "currentRatio"),
            },
            "financialsHistory": financials_history,
            "earningsHistory": earnings_hist,
            "analystConsensus": {
                "strongBuy": latest_rec.get("strongBuy", 0),
                "buy": latest_rec.get("buy", 0),
                "hold": latest_rec.get("hold", 0),
                "sell": latest_rec.get("sell", 0),
                "strongSell": latest_rec.get("strongSell", 0),
            },
            "peers": self._get_peers_list(ticker),
        }
        return self._set_cached(cache_key, out)

    def _fallback_sector(self, ticker: str) -> str:
        for s in FEATURED_STOCKS:
            if s["ticker"] == ticker:
                return s["sector"]
        return "Financial Services" if ("BICE" in ticker or "SANTANDER" in ticker) else "Equities"

    def _get_peers_list(self, ticker: str) -> List[str]:
        for s in FEATURED_STOCKS:
            if s["ticker"] == ticker:
                return s["peers"]
        if ticker.endswith(".SN"):
            return ["BSANTANDER.SN", "BICE.SN", "CHILE.SN", "BCI.SN"]
        return ["SPY", "MSFT", "AAPL", "GOOGL"]

    def get_peer_comparison(self, ticker: str) -> List[Dict[str, Any]]:
        ticker = ticker.strip().upper()
        peers = self._get_peers_list(ticker)[:4]
        tickers = [ticker] + [p for p in peers if p != ticker]

        def fetch_one(tk: str) -> Optional[Dict[str, Any]]:
            try:
                f = self.get_fundamentals(tk)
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
                    "isTarget": tk == ticker,
                }
            except Exception:
                return None

        # Pre-warm crumb once before spawning parallel peer fetches
        self._ensure_crumb()
        with ThreadPoolExecutor(max_workers=min(5, len(tickers))) as pool:
            results = list(pool.map(fetch_one, tickers))
        return [r for r in results if r is not None]

    def search_tickers(self, query: str) -> List[Dict[str, Any]]:
        q = query.strip()
        if not q:
            return FEATURED_STOCKS[:10]
        # Match featured first
        q_low = q.lower()
        local = [
            s for s in FEATURED_STOCKS
            if q_low in s["ticker"].lower() or q_low in s["name"].lower() or q_low in s["sector"].lower()
        ]
        try:
            r = self._client.get(
                "https://query1.finance.yahoo.com/v1/finance/search",
                params={"q": q, "quotesCount": 8, "newsCount": 0},
            )
            if r.status_code == 200:
                quotes = r.json().get("quotes") or []
                seen = {x["ticker"] for x in local}
                for item in quotes:
                    sym = item.get("symbol")
                    if sym and sym not in seen and item.get("quoteType") in ("EQUITY", "ETF", "MUTUALFUND"):
                        local.append({
                            "ticker": sym,
                            "name": item.get("longname") or item.get("shortname") or sym,
                            "market": item.get("exchDisp") or item.get("exchange") or "",
                            "sector": item.get("sector") or item.get("quoteType") or "",
                            "bank_group": "Búsqueda Global",
                        })
                        seen.add(sym)
        except Exception:
            pass
        return local[:12]

    def get_chile_macro(self) -> Dict[str, Any]:
        cached = self._get_cached("chile_macro", 900)
        if cached:
            return cached
        for _ in range(2):
            try:
                with httpx.Client(timeout=8.0, headers={"User-Agent": USER_AGENT}) as c:
                    r = c.get("https://mindicador.cl/api")
                    r.raise_for_status()
                    d = r.json()
                out = {
                    "uf": {"valor": d.get("uf", {}).get("valor"), "fecha": d.get("uf", {}).get("fecha")},
                    "dolar": {"valor": d.get("dolar", {}).get("valor"), "fecha": d.get("dolar", {}).get("fecha")},
                    "euro": {"valor": d.get("euro", {}).get("valor"), "fecha": d.get("euro", {}).get("fecha")},
                    "tpm": {"valor": d.get("tpm", {}).get("valor"), "fecha": d.get("tpm", {}).get("fecha")},
                    "ipc": {"valor": d.get("ipc", {}).get("valor"), "fecha": d.get("ipc", {}).get("fecha")},
                    "utm": {"valor": d.get("utm", {}).get("valor"), "fecha": d.get("utm", {}).get("fecha")},
                }
                return self._set_cached("chile_macro", out)
            except Exception:
                continue
        return {"uf": {"valor": 41495.04}, "dolar": {"valor": 1034.97}, "tpm": {"valor": 4.5}}


yahoo_session = YahooSession()

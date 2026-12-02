import os
import httpx
from datetime import datetime
from typing import Dict, Any, List, Optional


class SupabaseCollectiveClient:
    """
    Lightweight stateless PostgREST client for Supabase.
    Uses SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY from environment variables (Vercel / local .env).
    Gracefully becomes a no-op when Supabase is not yet configured.
    """

    def _config(self) -> tuple[str, str]:
        url = (os.environ.get("SUPABASE_URL") or "").strip().rstrip("/")
        key = (os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
        return url, key

    @property
    def enabled(self) -> bool:
        url, key = self._config()
        return bool(url and key and "supabase.co" in url)

    def _headers(self, prefer: str = "") -> Dict[str, str]:
        _, key = self._config()
        h = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
        if prefer:
            h["Prefer"] = prefer
        return h

    def log_interest(
        self,
        event_type: str,
        subject_type: str,
        subject_id: str,
        subject_name: str = "",
        bank: str = "",
        topic: str = "",
    ) -> None:
        if not self.enabled or not subject_id:
            return
        url, _ = self._config()
        try:
            with httpx.Client(timeout=4.0) as client:
                client.post(
                    f"{url}/rest/v1/market_interest_events",
                    headers=self._headers("return=minimal"),
                    json={
                        "event_type": event_type,
                        "subject_type": subject_type,
                        "subject_id": subject_id.strip().upper(),
                        "subject_name": (subject_name or "")[:160],
                        "bank": (bank or "")[:40],
                        "topic": (topic or "")[:120],
                    },
                )
        except Exception:
            pass

    def record_prediction(self, pred: Dict[str, Any], provider: str = "quant") -> bool:
        if not self.enabled:
            return False
        url, _ = self._config()
        row = {
            "id": pred["id"],
            "ticker": pred["ticker"],
            "name": pred["name"],
            "currency": pred.get("currency", "CLP"),
            "created_date": pred["createdDate"],
            "target_date": pred["targetDate"],
            "horizon_days": int(pred.get("horizonDays", 30)),
            "start_price": float(pred["startPrice"]),
            "target_price": float(pred["targetPrice"]),
            "expected_return_pct": float(pred["expectedReturnPct"]),
            "range_low": pred.get("rangeLow"),
            "range_high": pred.get("rangeHigh"),
            "direction": pred["direction"],
            "confidence_pct": pred.get("confidencePct"),
            "thesis": pred.get("thesis", ""),
            "engine": pred.get("engine", "Motor Cuantitativo"),
            "provider": provider or "quant",
            "is_backtest": bool(pred.get("isBacktest", False)),
            "status": "open",
        }
        try:
            with httpx.Client(timeout=6.0) as client:
                r = client.post(
                    f"{url}/rest/v1/predictions_ledger",
                    headers=self._headers("resolution=merge-duplicates,return=minimal"),
                    json=row,
                )
                return r.status_code in (200, 201, 204)
        except Exception:
            return False

    def get_ticker_calibration(self, ticker: str) -> Optional[Dict[str, Any]]:
        """Reads historical hit rate & bias for a specific ticker to feed back into new predictions."""
        if not self.enabled:
            return None
        url, _ = self._config()
        try:
            with httpx.Client(timeout=5.0) as client:
                r = client.get(
                    f"{url}/rest/v1/v_ticker_calibration",
                    headers=self._headers(),
                    params={"ticker": f"eq.{ticker.strip().upper()}", "limit": "1"},
                )
                if r.status_code == 200:
                    rows = r.json()
                    if rows:
                        return rows[0]
        except Exception:
            pass
        return None

    def list_open_due_predictions(self, include_all_open: bool = False) -> List[Dict[str, Any]]:
        if not self.enabled:
            return []
        url, _ = self._config()
        today = datetime.utcnow().strftime("%Y-%m-%d")
        params: Dict[str, str] = {"status": "eq.open", "order": "target_date.asc", "limit": "100"}
        if not include_all_open:
            params["or"] = f"(target_date.lte.{today},is_backtest.eq.true)"
        try:
            with httpx.Client(timeout=8.0) as client:
                r = client.get(f"{url}/rest/v1/predictions_ledger", headers=self._headers(), params=params)
                if r.status_code == 200:
                    return r.json()
        except Exception:
            pass
        return []

    def mark_prediction_verified(
        self,
        pred_id: str,
        final_price: float,
        actual_return_pct: float,
        direction_hit: bool,
        in_band: bool,
        error_mape_pct: float,
    ) -> bool:
        if not self.enabled:
            return False
        url, _ = self._config()
        try:
            with httpx.Client(timeout=6.0) as client:
                r = client.patch(
                    f"{url}/rest/v1/predictions_ledger",
                    headers=self._headers("return=minimal"),
                    params={"id": f"eq.{pred_id}"},
                    json={
                        "status": "verified",
                        "final_price": round(final_price, 4),
                        "actual_return_pct": round(actual_return_pct, 2),
                        "direction_hit": bool(direction_hit),
                        "in_band": bool(in_band),
                        "error_mape_pct": round(error_mape_pct, 2),
                        "verified_at": datetime.utcnow().isoformat(),
                    },
                )
                return r.status_code in (200, 204)
        except Exception:
            return False

    def get_community_pulse(self) -> Dict[str, Any]:
        """Aggregates collective ranking, trending stocks/funds, calibration memory, and recent verified ledger."""
        if not self.enabled:
            return {
                "connected": False,
                "modelRanking": [],
                "tickerCalibration": [],
                "trendingStocks": [],
                "trendingFunds": [],
                "recentPredictions": [],
            }
        url, _ = self._config()
        out: Dict[str, Any] = {
            "connected": True,
            "modelRanking": [],
            "tickerCalibration": [],
            "trendingStocks": [],
            "trendingFunds": [],
            "recentPredictions": [],
        }
        try:
            with httpx.Client(timeout=10.0) as client:
                h = self._headers()
                r1 = client.get(f"{url}/rest/v1/v_model_accuracy_ranking", headers=h, params={"limit": "12"})
                if r1.status_code == 200:
                    out["modelRanking"] = r1.json()

                r2 = client.get(f"{url}/rest/v1/v_ticker_calibration", headers=h, params={"limit": "15"})
                if r2.status_code == 200:
                    out["tickerCalibration"] = r2.json()

                r3 = client.get(
                    f"{url}/rest/v1/v_trending_interests",
                    headers=h,
                    params={"subject_type": "eq.stock", "limit": "10"},
                )
                if r3.status_code == 200:
                    out["trendingStocks"] = r3.json()

                r4 = client.get(
                    f"{url}/rest/v1/v_trending_interests",
                    headers=h,
                    params={"subject_type": "eq.fund", "limit": "10"},
                )
                if r4.status_code == 200:
                    out["trendingFunds"] = r4.json()

                r5 = client.get(
                    f"{url}/rest/v1/predictions_ledger",
                    headers=h,
                    params={"order": "created_at.desc", "limit": "20"},
                )
                if r5.status_code == 200:
                    out["recentPredictions"] = r5.json()
        except Exception as exc:
            out["warning"] = str(exc)
        return out


supabase_client = SupabaseCollectiveClient()

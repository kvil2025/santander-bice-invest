import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "santander_bice.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS portfolio_holdings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bank TEXT NOT NULL,              -- 'Santander' | 'BICE' | 'Otro'
                asset_type TEXT NOT NULL,        -- 'accion' | 'fondo_mutuo'
                symbol_or_run TEXT NOT NULL,     -- e.g. 'BSANTANDER.SN' or '8385-2'
                name TEXT NOT NULL,
                series TEXT DEFAULT '',
                quantity REAL NOT NULL DEFAULT 0,
                avg_cost REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'CLP',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS saved_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                module_id INTEGER NOT NULL,
                mode TEXT NOT NULL,              -- 'gemini' | 'quant'
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS funds_cache (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                payload_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )


def list_holdings() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM portfolio_holdings ORDER BY updated_at DESC, id DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def add_holding(data: Dict[str, Any]) -> Dict[str, Any]:
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO portfolio_holdings
            (bank, asset_type, symbol_or_run, name, series, quantity, avg_cost, currency, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["bank"],
                data["asset_type"],
                data["symbol_or_run"].strip().upper(),
                data["name"].strip(),
                data.get("series", "").strip(),
                float(data.get("quantity", 0)),
                float(data.get("avg_cost", 0)),
                data.get("currency", "CLP").upper(),
                data.get("notes", ""),
                now,
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM portfolio_holdings WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)


def delete_holding(holding_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM portfolio_holdings WHERE id = ?", (holding_id,))
        return cur.rowcount > 0


def get_setting(key: str, default: str = "") -> str:
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


def load_funds_cache(max_age_hours: int = 12) -> Optional[List[Dict[str, Any]]]:
    with get_conn() as conn:
        row = conn.execute("SELECT payload_json, updated_at FROM funds_cache WHERE id = 1").fetchone()
        if not row:
            return None
        try:
            updated = datetime.fromisoformat(row["updated_at"])
            if (datetime.utcnow() - updated).total_seconds() <= max_age_hours * 3600:
                return json.loads(row["payload_json"])
        except Exception:
            return None
    return None


def save_funds_cache(funds: List[Dict[str, Any]]) -> None:
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO funds_cache (id, payload_json, updated_at)
            VALUES (1, ?, ?)
            ON CONFLICT(id) DO UPDATE SET payload_json = excluded.payload_json, updated_at = excluded.updated_at
            """,
            (json.dumps(funds, ensure_ascii=False), now),
        )

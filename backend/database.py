from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "monitor.db"


def get_db_path() -> Path:
    env_path = os.environ.get("MONITOR_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path is not None else get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: Path | str | None = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS stocks (
                stock_code TEXT PRIMARY KEY,
                yf_ticker TEXT NOT NULL,
                hkex_stock_id INTEGER NOT NULL,
                sfc_code TEXT NOT NULL,
                name_zh TEXT NOT NULL,
                tier_badge TEXT NOT NULL,
                ipo_date TEXT NOT NULL,
                ipo_price_hkd REAL NOT NULL,
                unlock_date TEXT NOT NULL,
                unlock_shares_100m REAL NOT NULL,
                total_shares_100m REAL NOT NULL,
                unlock_pct_total REAL NOT NULL,
                float_or_h_shares_100m REAL NOT NULL,
                float_basis_label TEXT NOT NULL,
                unlock_pct_float REAL NOT NULL,
                baseline_price_hkd REAL NOT NULL,
                latest_price_hkd REAL NOT NULL,
                price_source TEXT NOT NULL,
                baseline_mcap_100m_hkd REAL NOT NULL,
                fin_period_label TEXT NOT NULL,
                fin_rev_text TEXT NOT NULL,
                fin_profit_text TEXT NOT NULL,
                val_metric_type TEXT NOT NULL,
                baseline_val_multiple REAL NOT NULL,
                pre_ipo_note TEXT NOT NULL,
                ccass_total_pct REAL,
                ccass_total_shares_100m REAL,
                csdc_pct REAL,
                baseline_csdc_pct REAL,
                ccass_broker_note TEXT,
                ccass_daily_broker_inflow_pct REAL DEFAULT 0.0,
                ccass_free_float_expansion_pct REAL DEFAULT 0.0,
                ccass_total_surge_pct REAL DEFAULT 0.0,
                sfc_short_date TEXT,
                sfc_short_shares_10k REAL,
                sfc_short_val_100m_hkd REAL,
                sfc_short_wow_pct REAL,
                adt_5d_100m_hkd REAL,
                borrow_rate_pct REAL,
                full_circulation_approved INTEGER DEFAULT 0,
                buyback_exec_detected INTEGER DEFAULT 0,
                placing_or_cb_detected INTEGER DEFAULT 0,
                wvr_or_placing_detected INTEGER DEFAULT 0,
                default_position_hkd REAL DEFAULT 10000000.0,
                default_holding_days INTEGER DEFAULT 20,
                hkex_short_eligible INTEGER DEFAULT 1,
                hkex_ds_effective_date TEXT DEFAULT '2026-12-11',
                tick_rule_exempt INTEGER DEFAULT 0,
                ibkr_available_shares INTEGER DEFAULT 0,
                ibkr_fee_rate_pct REAL,
                ibkr_rebate_rate_pct REAL,
                ibkr_updated_at TEXT DEFAULT '2026-12-16 09:02 HKT',
                hkex_daily_short_date TEXT DEFAULT '2026-12-15',
                hkex_daily_short_shares INTEGER DEFAULT 0,
                hkex_daily_short_hkd REAL DEFAULT 0.0,
                hkex_daily_total_hkd REAL DEFAULT 0.0,
                hkex_daily_short_ratio_pct REAL DEFAULT 0.0,
                phillip_sbl_available INTEGER DEFAULT 0,
                warrant_kw TEXT DEFAULT '',
                listed_puts_json TEXT DEFAULT '[]',
                borrow_routing_advice TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS pre_ipo_rounds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL,
                round_order INTEGER NOT NULL,
                round_name TEXT NOT NULL,
                currency TEXT NOT NULL,
                cost_orig REAL,
                is_estimated INTEGER DEFAULT 0,
                FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS announcements (
                news_id TEXT PRIMARY KEY,
                stock_code TEXT NOT NULL,
                date_time TEXT NOT NULL,
                title TEXT NOT NULL,
                category TEXT,
                file_url TEXT,
                matched_trigger TEXT,
                FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS ccass_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL,
                snapshot_date TEXT NOT NULL,
                ccass_total_pct REAL,
                ccass_total_shares INTEGER,
                csdc_pct REAL,
                hsbc_pct REAL,
                top_foreign_pct REAL,
                raw_source TEXT,
                UNIQUE(stock_code, snapshot_date),
                FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS trigger_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                checked_at TEXT NOT NULL,
                stock_code TEXT NOT NULL,
                trigger_status TEXT NOT NULL,
                severity TEXT NOT NULL,
                detail TEXT NOT NULL,
                FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS borrow_venues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL,
                venue_order INTEGER NOT NULL,
                venue_key TEXT NOT NULL,
                venue_name TEXT NOT NULL,
                venue_type TEXT NOT NULL,
                availability_status TEXT NOT NULL,
                available_shares INTEGER,
                indicative_rate_pct REAL,
                is_auto INTEGER DEFAULT 0,
                notes TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(stock_code, venue_key),
                FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS borrow_pool_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                captured_at TEXT NOT NULL,
                stock_code TEXT NOT NULL,
                ibkr_available_shares INTEGER NOT NULL,
                ibkr_fee_rate_pct REAL,
                hkex_daily_short_hkd REAL,
                hkex_daily_short_ratio_pct REAL,
                FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
            );
            """
        )
        _migrate_stocks_columns(conn)
        conn.commit()
    finally:
        conn.close()


def _migrate_stocks_columns(conn: sqlite3.Connection) -> None:
    existing = {
        r["name"] for r in conn.execute("PRAGMA table_info(stocks)").fetchall()
    }
    migrations = [
        ("hkex_short_eligible", "INTEGER DEFAULT 1"),
        ("hkex_ds_effective_date", "TEXT DEFAULT '2026-12-11'"),
        ("tick_rule_exempt", "INTEGER DEFAULT 0"),
        ("ibkr_available_shares", "INTEGER DEFAULT 0"),
        ("ibkr_fee_rate_pct", "REAL"),
        ("ibkr_rebate_rate_pct", "REAL"),
        ("ibkr_updated_at", "TEXT DEFAULT '2026-12-16 09:02 HKT'"),
        ("hkex_daily_short_date", "TEXT DEFAULT '2026-12-15'"),
        ("hkex_daily_short_shares", "INTEGER DEFAULT 0"),
        ("hkex_daily_short_hkd", "REAL DEFAULT 0.0"),
        ("hkex_daily_total_hkd", "REAL DEFAULT 0.0"),
        ("hkex_daily_short_ratio_pct", "REAL DEFAULT 0.0"),
        ("phillip_sbl_available", "INTEGER DEFAULT 0"),
        ("warrant_kw", "TEXT DEFAULT ''"),
        ("listed_puts_json", "TEXT DEFAULT '[]'"),
        ("borrow_routing_advice", "TEXT DEFAULT ''"),
    ]
    for col_name, col_def in migrations:
        if col_name not in existing:
            conn.execute(f"ALTER TABLE stocks ADD COLUMN {col_name} {col_def}")


def get_settings(conn: sqlite3.Connection) -> dict[str, str]:
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {r["key"]: r["value"] for r in rows}


def update_settings(conn: sqlite3.Connection, updates: dict[str, str]) -> dict[str, str]:
    for key, value in updates.items():
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
    conn.commit()
    return get_settings(conn)


def get_all_stocks(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT * FROM stocks
        ORDER BY unlock_date ASC,
            CASE stock_code
                WHEN '03317.HK' THEN 1
                WHEN '06651.HK' THEN 2
                WHEN '06600.HK' THEN 3
                WHEN '06082.HK' THEN 4
                WHEN '02513.HK' THEN 5
                WHEN '00100.HK' THEN 6
                ELSE 99
            END ASC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def get_stock(conn: sqlite3.Connection, stock_code: str) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM stocks WHERE stock_code = ?", (stock_code,)
    ).fetchone()
    return dict(row) if row else None


def update_stock_fields(
    conn: sqlite3.Connection, stock_code: str, fields: dict[str, Any]
) -> dict[str, Any] | None:
    if not fields:
        return get_stock(conn, stock_code)
    allowed_cols = {
        "latest_price_hkd",
        "price_source",
        "ccass_total_pct",
        "ccass_total_shares_100m",
        "csdc_pct",
        "ccass_broker_note",
        "ccass_daily_broker_inflow_pct",
        "ccass_free_float_expansion_pct",
        "ccass_total_surge_pct",
        "sfc_short_date",
        "sfc_short_shares_10k",
        "sfc_short_val_100m_hkd",
        "sfc_short_wow_pct",
        "adt_5d_100m_hkd",
        "borrow_rate_pct",
        "full_circulation_approved",
        "buyback_exec_detected",
        "placing_or_cb_detected",
        "wvr_or_placing_detected",
        "default_position_hkd",
        "default_holding_days",
        "hkex_short_eligible",
        "hkex_ds_effective_date",
        "tick_rule_exempt",
        "ibkr_available_shares",
        "ibkr_fee_rate_pct",
        "ibkr_rebate_rate_pct",
        "ibkr_updated_at",
        "hkex_daily_short_date",
        "hkex_daily_short_shares",
        "hkex_daily_short_hkd",
        "hkex_daily_total_hkd",
        "hkex_daily_short_ratio_pct",
        "phillip_sbl_available",
        "warrant_kw",
        "listed_puts_json",
        "borrow_routing_advice",
    }
    clean = {k: v for k, v in fields.items() if k in allowed_cols}
    if not clean:
        return get_stock(conn, stock_code)
    set_clause = ", ".join(f"{col} = ?" for col in clean.keys())
    values = list(clean.values()) + [stock_code]
    conn.execute(f"UPDATE stocks SET {set_clause} WHERE stock_code = ?", values)
    conn.commit()
    return get_stock(conn, stock_code)


def get_pre_ipo_rounds(conn: sqlite3.Connection, stock_code: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, stock_code, round_order, round_name, currency, cost_orig, is_estimated "
        "FROM pre_ipo_rounds WHERE stock_code = ? ORDER BY round_order ASC, id ASC",
        (stock_code,),
    ).fetchall()
    return [dict(r) for r in rows]


def replace_pre_ipo_rounds(
    conn: sqlite3.Connection, stock_code: str, rounds: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    conn.execute("DELETE FROM pre_ipo_rounds WHERE stock_code = ?", (stock_code,))
    for idx, rnd in enumerate(rounds, start=1):
        cost_val = rnd.get("cost_orig")
        if cost_val == "" or cost_val is None:
            parsed_cost = None
        else:
            parsed_cost = float(cost_val)
        conn.execute(
            "INSERT INTO pre_ipo_rounds (stock_code, round_order, round_name, currency, cost_orig, is_estimated) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                stock_code,
                int(rnd.get("round_order", idx)),
                str(rnd["round_name"]).strip() or f"輪次 {idx}",
                str(rnd.get("currency", "RMB")).upper(),
                parsed_cost,
                int(bool(rnd.get("is_estimated", 0))),
            ),
        )
    conn.commit()
    return get_pre_ipo_rounds(conn, stock_code)


def get_announcements(
    conn: sqlite3.Connection, stock_code: str, limit: int = 20
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT news_id, stock_code, date_time, title, category, file_url, matched_trigger "
        "FROM announcements WHERE stock_code = ? "
        "ORDER BY news_id DESC LIMIT ?",
        (stock_code, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def upsert_announcements(
    conn: sqlite3.Connection, items: list[dict[str, Any]]
) -> int:
    count = 0
    for item in items:
        conn.execute(
            """
            INSERT INTO announcements (news_id, stock_code, date_time, title, category, file_url, matched_trigger)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(news_id) DO UPDATE SET
                date_time = excluded.date_time,
                title = excluded.title,
                category = excluded.category,
                file_url = excluded.file_url,
                matched_trigger = excluded.matched_trigger
            """,
            (
                str(item["news_id"]),
                item["stock_code"],
                item["date_time"],
                item["title"],
                item.get("category", ""),
                item.get("file_url", ""),
                item.get("matched_trigger", ""),
            ),
        )
        count += 1
    conn.commit()
    return count


def upsert_ccass_snapshot(
    conn: sqlite3.Connection, snapshot: dict[str, Any]
) -> None:
    conn.execute(
        """
        INSERT INTO ccass_snapshots (
            stock_code, snapshot_date, ccass_total_pct, ccass_total_shares,
            csdc_pct, hsbc_pct, top_foreign_pct, raw_source
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(stock_code, snapshot_date) DO UPDATE SET
            ccass_total_pct = excluded.ccass_total_pct,
            ccass_total_shares = excluded.ccass_total_shares,
            csdc_pct = excluded.csdc_pct,
            hsbc_pct = excluded.hsbc_pct,
            top_foreign_pct = excluded.top_foreign_pct,
            raw_source = excluded.raw_source
        """,
        (
            snapshot["stock_code"],
            snapshot["snapshot_date"],
            snapshot.get("ccass_total_pct"),
            snapshot.get("ccass_total_shares"),
            snapshot.get("csdc_pct"),
            snapshot.get("hsbc_pct"),
            snapshot.get("top_foreign_pct"),
            snapshot.get("raw_source", ""),
        ),
    )
    conn.commit()


def get_latest_ccass_snapshots(
    conn: sqlite3.Connection, stock_code: str, limit: int = 2
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM ccass_snapshots WHERE stock_code = ? ORDER BY snapshot_date DESC LIMIT ?",
        (stock_code, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def insert_trigger_log(
    conn: sqlite3.Connection,
    checked_at: str,
    stock_code: str,
    trigger_status: str,
    severity: str,
    detail: str,
) -> None:
    conn.execute(
        "INSERT INTO trigger_logs (checked_at, stock_code, trigger_status, severity, detail) "
        "VALUES (?, ?, ?, ?, ?)",
        (checked_at, stock_code, trigger_status, severity, detail),
    )
    conn.commit()


def get_recent_trigger_logs(
    conn: sqlite3.Connection, limit: int = 30
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM trigger_logs ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def get_borrow_venues(
    conn: sqlite3.Connection, stock_code: str
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT id, stock_code, venue_order, venue_key, venue_name, venue_type,
               availability_status, available_shares, indicative_rate_pct,
               is_auto, notes, updated_at
        FROM borrow_venues
        WHERE stock_code = ?
        ORDER BY venue_order ASC, id ASC
        """,
        (stock_code,),
    ).fetchall()
    return [dict(r) for r in rows]


def upsert_borrow_venue(conn: sqlite3.Connection, venue: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO borrow_venues (
            stock_code, venue_order, venue_key, venue_name, venue_type,
            availability_status, available_shares, indicative_rate_pct,
            is_auto, notes, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(stock_code, venue_key) DO UPDATE SET
            venue_order = excluded.venue_order,
            venue_name = excluded.venue_name,
            venue_type = excluded.venue_type,
            availability_status = excluded.availability_status,
            available_shares = excluded.available_shares,
            indicative_rate_pct = excluded.indicative_rate_pct,
            is_auto = excluded.is_auto,
            notes = excluded.notes,
            updated_at = excluded.updated_at
        """,
        (
            venue["stock_code"],
            int(venue.get("venue_order", 1)),
            venue["venue_key"],
            venue["venue_name"],
            venue["venue_type"],
            venue["availability_status"],
            venue.get("available_shares"),
            venue.get("indicative_rate_pct"),
            int(bool(venue.get("is_auto", 0))),
            venue["notes"],
            venue["updated_at"],
        ),
    )
    conn.commit()


def update_borrow_venue_fields(
    conn: sqlite3.Connection,
    stock_code: str,
    venue_key: str,
    fields: dict[str, Any],
) -> list[dict[str, Any]]:
    allowed = {
        "availability_status",
        "available_shares",
        "indicative_rate_pct",
        "notes",
        "updated_at",
    }
    clean = {k: v for k, v in fields.items() if k in allowed}
    if clean:
        set_clause = ", ".join(f"{col} = ?" for col in clean.keys())
        values = list(clean.values()) + [stock_code, venue_key]
        conn.execute(
            f"UPDATE borrow_venues SET {set_clause} WHERE stock_code = ? AND venue_key = ?",
            values,
        )
        conn.commit()
    return get_borrow_venues(conn, stock_code)


def insert_borrow_pool_snapshot(
    conn: sqlite3.Connection, snapshot: dict[str, Any]
) -> None:
    conn.execute(
        """
        INSERT INTO borrow_pool_snapshots (
            captured_at, stock_code, ibkr_available_shares, ibkr_fee_rate_pct,
            hkex_daily_short_hkd, hkex_daily_short_ratio_pct
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            snapshot["captured_at"],
            snapshot["stock_code"],
            int(snapshot.get("ibkr_available_shares") or 0),
            snapshot.get("ibkr_fee_rate_pct"),
            snapshot.get("hkex_daily_short_hkd"),
            snapshot.get("hkex_daily_short_ratio_pct"),
        ),
    )
    conn.commit()


def get_borrow_pool_snapshots(
    conn: sqlite3.Connection, stock_code: str, limit: int = 10
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM borrow_pool_snapshots WHERE stock_code = ? ORDER BY id DESC LIMIT ?",
        (stock_code, limit),
    ).fetchall()
    return [dict(r) for r in rows]


"""SQLite storage, CSV ETL ingestion, offer comparator, and SQL analytics runner."""

from __future__ import annotations

import csv
import hashlib
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .config import PROJECT_ROOT, get_db_path

SQL_DIR = PROJECT_ROOT / "sql"
VALID_SENIORITIES = ("junior", "mid", "senior", "staff")
VALID_WORK_MODES = ("remote", "hybrid", "onsite")


@contextmanager
def connect(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    resolved = get_db_path(db_path)
    conn = sqlite3.connect(str(resolved))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> Path:
    resolved = get_db_path(db_path)
    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    with connect(resolved) as conn:
        conn.executescript(schema_sql)
    return resolved


def load_analytics_queries() -> dict[str, str]:
    raw = (SQL_DIR / "analytics.sql").read_text(encoding="utf-8")
    pattern = re.compile(r"--\s*\[query:\s*([a-zA-Z0-9_]+)\s*\]")
    matches = list(pattern.finditer(raw))
    queries: dict[str, str] = {}
    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw)
        queries[m.group(1)] = raw[start:end].strip()
    return queries


def seed_demo_data(db_path: str | Path | None = None) -> int:
    init_db(db_path)
    with connect(db_path) as conn:
        existing = conn.execute("SELECT COUNT(*) AS cnt FROM salary_records").fetchone()["cnt"]
        if existing > 0:
            return 0
        seed_sql = (SQL_DIR / "seed.sql").read_text(encoding="utf-8")
        conn.executescript(seed_sql)
        return int(conn.execute("SELECT COUNT(*) AS cnt FROM salary_records").fetchone()["cnt"])


def compute_fingerprint(rec: dict[str, Any]) -> str:
    raw = "|".join([
        str(rec.get("role_title", "")).strip().lower(),
        str(rec.get("role_family", "")).strip().lower(),
        str(rec.get("seniority", "")).strip().lower(),
        str(rec.get("city_id", "")).strip().lower(),
        str(round(float(rec.get("base_salary_local", 0)), 2)),
        str(rec.get("currency", "USD")).strip().upper(),
        str(rec.get("work_mode", "hybrid")).strip().lower(),
        str(rec.get("recorded_year", 2026)),
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def insert_salary_record(
    rec: dict[str, Any],
    *,
    source_name: str = "api",
    db_path: str | Path | None = None,
) -> tuple[int, bool]:
    """Insert a normalized salary record; returns (record_id, created_bool)."""
    init_db(db_path)
    seniority = str(rec.get("seniority", "mid")).strip().lower()
    if seniority not in VALID_SENIORITIES:
        raise ValueError(f"Invalid seniority '{seniority}'. Choose from {VALID_SENIORITIES}.")
    work_mode = str(rec.get("work_mode", "hybrid")).strip().lower()
    if work_mode not in VALID_WORK_MODES:
        raise ValueError(f"Invalid work_mode '{work_mode}'. Choose from {VALID_WORK_MODES}.")

    fp = rec.get("fingerprint") or compute_fingerprint(rec)
    with connect(db_path) as conn:
        existing = conn.execute("SELECT id FROM salary_records WHERE fingerprint = ?", (fp,)).fetchone()
        if existing:
            return int(existing["id"]), False

        cur = conn.execute(
            """
            INSERT INTO salary_records (
                fingerprint, role_title, role_family, seniority, city_id,
                base_salary_local, bonus_local, equity_annual_local, currency,
                work_mode, source_name, recorded_year
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fp,
                str(rec["role_title"]).strip(),
                str(rec["role_family"]).strip().lower(),
                seniority,
                str(rec["city_id"]).strip().lower(),
                float(rec["base_salary_local"]),
                float(rec.get("bonus_local", 0.0) or 0.0),
                float(rec.get("equity_annual_local", 0.0) or 0.0),
                str(rec["currency"]).strip().upper(),
                work_mode,
                source_name,
                int(rec.get("recorded_year", 2026) or 2026),
            ),
        )
        return int(cur.lastrowid), True


def ingest_csv(csv_path: str | Path, db_path: str | Path | None = None) -> dict[str, Any]:
    """Run a validated CSV ETL import into salary_records and log to etl_runs."""
    init_db(db_path)
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    rows_read = 0
    rows_inserted = 0
    rows_skipped = 0

    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows_read += 1
            try:
                _, created = insert_salary_record(row, source_name=path.name, db_path=db_path)
                if created:
                    rows_inserted += 1
                else:
                    rows_skipped += 1
            except (KeyError, ValueError, sqlite3.IntegrityError):
                rows_skipped += 1

    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO etl_runs (source_name, rows_read, rows_inserted, rows_skipped, status)
            VALUES (?, ?, ?, ?, 'completed')
            """,
            (path.name, rows_read, rows_inserted, rows_skipped),
        )
        run_id = int(cur.lastrowid)

    return {
        "etl_run_id": run_id,
        "source_name": path.name,
        "rows_read": rows_read,
        "rows_inserted": rows_inserted,
        "rows_skipped": rows_skipped,
    }


def run_named_query(name: str, db_path: str | Path | None = None) -> list[dict[str, Any]]:
    queries = load_analytics_queries()
    if name not in queries:
        raise KeyError(f"Unknown analytics query: {name}")
    init_db(db_path)
    with connect(db_path) as conn:
        rows = conn.execute(queries[name]).fetchall()
    return [dict(r) for r in rows]


def list_cities(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    init_db(db_path)
    with connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT c.*, er.usd_rate
            FROM cities c
            JOIN exchange_rates er ON er.currency = c.currency
            ORDER BY c.country_code ASC, c.city_name ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def list_etl_runs(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    init_db(db_path)
    with connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM etl_runs ORDER BY id DESC LIMIT 20").fetchall()
    return [dict(r) for r in rows]


def query_benchmarks(
    *,
    role_family: str | None = None,
    seniority: str | None = None,
    country_code: str | None = None,
    city_id: str | None = None,
    work_mode: str | None = None,
    limit: int = 100,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    init_db(db_path)
    clauses = ["1 = 1"]
    params: list[Any] = []
    if role_family:
        clauses.append("role_family = ?")
        params.append(role_family.strip().lower())
    if seniority:
        clauses.append("seniority = ?")
        params.append(seniority.strip().lower())
    if country_code:
        clauses.append("UPPER(country_code) = ?")
        params.append(country_code.strip().upper())
    if city_id:
        clauses.append("city_id = ?")
        params.append(city_id.strip().lower())
    if work_mode:
        clauses.append("work_mode = ?")
        params.append(work_mode.strip().lower())

    sql = f"""
        SELECT *
        FROM v_salary_normalized
        WHERE {' AND '.join(clauses)}
        ORDER BY col_adjusted_usd DESC, total_comp_usd DESC
        LIMIT ?
    """
    params.append(limit)
    with connect(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def compare_offers(
    offers: list[dict[str, Any]],
    *,
    role_family: str | None = None,
    seniority: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Compare two or more job offers by net pay, annual rent burden, COL-adjusted USD, and SQL percentile."""
    init_db(db_path)
    evaluated: list[dict[str, Any]] = []

    with connect(db_path) as conn:
        for idx, offer in enumerate(offers, start=1):
            city_id = str(offer["city_id"]).strip().lower()
            city = conn.execute(
                """
                SELECT c.*, er.usd_rate
                FROM cities c
                JOIN exchange_rates er ON er.currency = c.currency
                WHERE c.city_id = ?
                """,
                (city_id,),
            ).fetchone()
            if not city:
                raise ValueError(f"Unknown city_id '{city_id}'")

            base = float(offer["base_salary_local"])
            bonus = float(offer.get("bonus_local", 0.0) or 0.0)
            equity = float(offer.get("equity_annual_local", 0.0) or 0.0)
            total_local = base + bonus + equity
            total_usd = round(total_local * float(city["usd_rate"]), 2)
            col_index = float(city["col_index"])
            col_adjusted_usd = round(total_usd * (100.0 / col_index), 2)

            tax_rate = float(city["effective_tax_rate_mid"])
            est_net_local = round(total_local * (1.0 - tax_rate), 2)
            annual_rent_local = round(float(city["avg_1br_rent_monthly"]) * 12.0, 2)
            post_rent_local = round(est_net_local - annual_rent_local, 2)
            post_rent_usd = round(post_rent_local * float(city["usd_rate"]), 2)

            # Compute empirical percentile against stored SQL benchmarks
            p_clauses = ["1 = 1"]
            p_params: list[Any] = []
            if role_family:
                p_clauses.append("role_family = ?")
                p_params.append(role_family.strip().lower())
            if seniority:
                p_clauses.append("seniority = ?")
                p_params.append(seniority.strip().lower())

            peer_rows = conn.execute(
                f"SELECT total_comp_usd FROM v_salary_normalized WHERE {' AND '.join(p_clauses)}",
                p_params,
            ).fetchall()
            if peer_rows:
                below_or_eq = sum(1 for r in peer_rows if float(r["total_comp_usd"]) <= total_usd)
                market_percentile = round(100.0 * below_or_eq / len(peer_rows), 1)
            else:
                market_percentile = 50.0

            evaluated.append({
                "label": str(offer.get("label") or f"Offer {idx}"),
                "city_id": city_id,
                "city_name": city["city_name"],
                "country_code": city["country_code"],
                "currency": city["currency"],
                "col_index": col_index,
                "total_comp_local": round(total_local, 2),
                "total_comp_usd": total_usd,
                "col_adjusted_usd": col_adjusted_usd,
                "est_net_local": est_net_local,
                "annual_rent_local": annual_rent_local,
                "post_rent_savings_usd": post_rent_usd,
                "market_percentile": market_percentile,
            })

    evaluated.sort(key=lambda item: item["col_adjusted_usd"], reverse=True)
    for rank, item in enumerate(evaluated, start=1):
        item["purchasing_power_rank"] = rank
    return evaluated


def get_dashboard_stats(db_path: str | Path | None = None) -> dict[str, Any]:
    init_db(db_path)
    with connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM salary_records) AS total_records,
                (SELECT COUNT(*) FROM cities) AS total_cities,
                (SELECT COUNT(DISTINCT role_family) FROM salary_records) AS role_families,
                (SELECT ROUND(AVG(col_adjusted_usd), 0) FROM v_salary_normalized) AS avg_col_usd,
                (SELECT COUNT(*) FROM etl_runs) AS etl_runs
            """
        ).fetchone()
    return {
        "total_records": row["total_records"] or 0,
        "total_cities": row["total_cities"] or 0,
        "role_families": row["role_families"] or 0,
        "avg_col_usd": int(row["avg_col_usd"] or 0),
        "etl_runs": row["etl_runs"] or 0,
    }

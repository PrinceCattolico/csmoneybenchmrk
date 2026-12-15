"""Command-line interface for Salary-Bench-API."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from .config import get_api_config
from .db import (
    compare_offers,
    ingest_csv,
    init_db,
    query_benchmarks,
    run_named_query,
    seed_demo_data,
)


def _print_table(headers: list[str], rows: list[list[object]]) -> None:
    if not rows:
        print("  (no records found)")
        return
    str_rows = [[str(c) for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in str_rows)) for i, h in enumerate(headers)]
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    fmt = "| " + " | ".join(f"{{:<{w}}}" for w in widths) + " |"
    print(sep)
    print(fmt.format(*headers))
    print(sep)
    for r in str_rows:
        print(fmt.format(*r))
    print(sep)


def cmd_init(args: argparse.Namespace) -> int:
    path = init_db(args.db)
    print(f"Initialized Salary-Bench SQLite database at: {path}")
    return 0


def cmd_seed(args: argparse.Namespace) -> int:
    count = seed_demo_data(args.db)
    if count:
        print(f"Seeded {count} tech salary records across 12 UK/US/EU cities.")
    else:
        print("Database already contains salary records; skipping seed.")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    summary = ingest_csv(args.csv, db_path=args.db)
    print(
        f"ETL Run #{summary['etl_run_id']} ({summary['source_name']}): "
        f"read={summary['rows_read']}, inserted={summary['rows_inserted']}, skipped={summary['rows_skipped']}"
    )
    return 0


def cmd_benchmarks(args: argparse.Namespace) -> int:
    rows = query_benchmarks(
        role_family=args.role,
        seniority=args.level,
        country_code=args.country,
        work_mode=args.mode,
        limit=args.limit,
        db_path=args.db,
    )
    print("\n=== Salary Benchmarks (SQL PERCENT_RANK & COL Adjusted) ===")
    _print_table(
        ["Role", "Level", "City", "Local Comp", "USD Comp", "COL-Adj USD", "Pctl", "Q"],
        [
            [
                r["role_title"][:28],
                r["seniority"],
                f"{r['city_name']} ({r['country_code']})",
                f"{r['currency']} {r['total_comp_local']:,.0f}",
                f"${r['total_comp_usd']:,.0f}",
                f"${r['col_adjusted_usd']:,.0f}",
                f"P{r['role_percentile']:.0f}",
                f"Q{r['comp_quartile']}",
            ]
            for r in rows
        ],
    )
    return 0


def cmd_cities(args: argparse.Namespace) -> int:
    rows = run_named_query("city_purchasing_power", args.db)
    print("\n=== City Purchasing Power Ranking (SQL DENSE_RANK) ===")
    _print_table(
        ["Rank", "City", "Country", "COL Index", "Avg Raw USD", "COL-Adj USD", "COL Delta"],
        [
            [
                f"#{r['purchasing_power_rank']}",
                r["city_name"],
                r["country_code"],
                r["col_index"],
                f"${r['avg_raw_usd']:,.0f}",
                f"${r['avg_col_adjusted_usd']:,.0f}",
                f"{r['col_bonus_usd']:+,.0f}",
            ]
            for r in rows
        ],
    )
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    offers = [
        {"label": "Offer A", "city_id": args.city_a, "base_salary_local": args.salary_a, "bonus_local": args.bonus_a},
        {"label": "Offer B", "city_id": args.city_b, "base_salary_local": args.salary_b, "bonus_local": args.bonus_b},
    ]
    results = compare_offers(offers, role_family=args.role, seniority=args.level, db_path=args.db)
    print("\n=== Side-by-Side Offer Comparison ===")
    _print_table(
        ["Rank", "Offer", "City", "Gross Local", "USD", "COL-Adj USD", "Post-Rent USD", "Market Pctl"],
        [
            [
                f"#{r['purchasing_power_rank']}",
                r["label"],
                f"{r['city_name']} ({r['country_code']})",
                f"{r['currency']} {r['total_comp_local']:,.0f}",
                f"${r['total_comp_usd']:,.0f}",
                f"${r['col_adjusted_usd']:,.0f}",
                f"${r['post_rent_savings_usd']:,.0f}",
                f"P{r['market_percentile']:.0f}",
            ]
            for r in results
        ],
    )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    rows = query_benchmarks(limit=500, db_path=args.db)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "id", "role_title", "role_family", "seniority", "city_name", "country_code",
        "work_mode", "currency", "total_comp_local", "total_comp_usd", "col_adjusted_usd",
        "role_percentile", "comp_quartile",
    ]
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fields})
    print(f"Exported {len(rows)} salary benchmarks to {out}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn  # type: ignore

    host, port = get_api_config()
    if args.host:
        host = args.host
    if args.port:
        port = args.port
    print(f"Starting Salary-Bench-API on http://{host}:{port} (Swagger docs: http://{host}:{port}/docs)")
    uvicorn.run("salary_bench.api:app", host=host, port=port, reload=args.reload)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="salary_bench",
        description="Tech Salary & Cost-of-Living Benchmark ETL + FastAPI",
    )
    parser.add_argument("--db", default=None, help="Optional path to SQLite database.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize SQLite schema and views.").set_defaults(func=cmd_init)
    sub.add_parser("seed", help="Load sample UK/US/EU tech salary dataset.").set_defaults(func=cmd_seed)

    p_ing = sub.add_parser("ingest", help="Run CSV ETL import into salary_records.")
    p_ing.add_argument("--csv", required=True, help="Path to CSV file.")
    p_ing.set_defaults(func=cmd_ingest)

    p_bench = sub.add_parser("benchmarks", help="List normalized salary benchmarks.")
    p_bench.add_argument("--role", default=None)
    p_bench.add_argument("--level", default=None)
    p_bench.add_argument("--country", default=None)
    p_bench.add_argument("--mode", default=None)
    p_bench.add_argument("--limit", type=int, default=20)
    p_bench.set_defaults(func=cmd_benchmarks)

    sub.add_parser("cities", help="Rank cities by COL-adjusted purchasing power.").set_defaults(func=cmd_cities)

    p_cmp = sub.add_parser("compare", help="Compare two job offers side by side.")
    p_cmp.add_argument("--city-a", required=True)
    p_cmp.add_argument("--salary-a", type=float, required=True)
    p_cmp.add_argument("--bonus-a", type=float, default=0.0)
    p_cmp.add_argument("--city-b", required=True)
    p_cmp.add_argument("--salary-b", type=float, required=True)
    p_cmp.add_argument("--bonus-b", type=float, default=0.0)
    p_cmp.add_argument("--role", default=None)
    p_cmp.add_argument("--level", default=None)
    p_cmp.set_defaults(func=cmd_compare)

    p_exp = sub.add_parser("export", help="Export normalized benchmarks to CSV.")
    p_exp.add_argument("--out", default="exports/salary_benchmarks.csv")
    p_exp.set_defaults(func=cmd_export)

    p_srv = sub.add_parser("serve", help="Start FastAPI server + interactive Swagger /docs.")
    p_srv.add_argument("--host", default=None)
    p_srv.add_argument("--port", type=int, default=None)
    p_srv.add_argument("--reload", action="store_true")
    p_srv.set_defaults(func=cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())

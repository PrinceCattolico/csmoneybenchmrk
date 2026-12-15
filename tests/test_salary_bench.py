"""Unit and FastAPI endpoint tests for Salary-Bench-API."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from salary_bench.cli import main as cli_main
from salary_bench.config import PROJECT_ROOT
from salary_bench.db import (
    compare_offers,
    ingest_csv,
    list_etl_runs,
    query_benchmarks,
    run_named_query,
    seed_demo_data,
)


class TestSalaryBench(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_salary.db"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_seed_and_window_percentiles(self) -> None:
        count = seed_demo_data(self.db_path)
        self.assertGreaterEqual(count, 35)

        benchmarks = query_benchmarks(role_family="data_engineering", db_path=self.db_path)
        self.assertGreater(len(benchmarks), 5)
        for row in benchmarks:
            self.assertGreaterEqual(row["role_percentile"], 0.0)
            self.assertLessEqual(row["role_percentile"], 100.0)
            self.assertIn(row["comp_quartile"], (1, 2, 3, 4))

        city_ranks = run_named_query("city_purchasing_power", self.db_path)
        self.assertGreaterEqual(len(city_ranks), 10)
        self.assertEqual(city_ranks[0]["purchasing_power_rank"], 1)

    def test_csv_etl_ingestion_and_deduplication(self) -> None:
        seed_demo_data(self.db_path)
        sample_csv = PROJECT_ROOT / "data" / "sample_import.csv"

        run1 = ingest_csv(sample_csv, db_path=self.db_path)
        self.assertEqual(run1["rows_read"], 3)
        self.assertEqual(run1["rows_inserted"], 3)
        self.assertEqual(run1["rows_skipped"], 0)

        # Re-importing the exact same CSV should deduplicate cleanly
        run2 = ingest_csv(sample_csv, db_path=self.db_path)
        self.assertEqual(run2["rows_inserted"], 0)
        self.assertEqual(run2["rows_skipped"], 3)

        runs = list_etl_runs(self.db_path)
        self.assertGreaterEqual(len(runs), 3)

    def test_offer_comparison_col_purchasing_power(self) -> None:
        seed_demo_data(self.db_path)
        ranked = compare_offers(
            [
                {"label": "Northampton Offer", "city_id": "northampton-uk", "base_salary_local": 45000},
                {"label": "London Offer", "city_id": "london-uk", "base_salary_local": 55000},
            ],
            role_family="data_engineering",
            seniority="mid",
            db_path=self.db_path,
        )
        self.assertEqual(len(ranked), 2)
        # Northampton COL 52 vs London COL 84: £45k in Northampton has higher real purchasing power than £55k in London
        self.assertEqual(ranked[0]["label"], "Northampton Offer")
        self.assertEqual(ranked[0]["purchasing_power_rank"], 1)

    def test_cli_export_csv(self) -> None:
        seed_demo_data(self.db_path)
        out_csv = Path(self.tmp.name) / "bench.csv"
        rc = cli_main(["--db", str(self.db_path), "export", "--out", str(out_csv)])
        self.assertEqual(rc, 0)
        self.assertIn("Northampton", out_csv.read_text(encoding="utf-8"))

    def test_fastapi_endpoints(self) -> None:
        try:
            from fastapi.testclient import TestClient  # type: ignore
            from salary_bench.api import create_app
        except ImportError:
            self.skipTest("fastapi/httpx not installed in this environment")

        seed_demo_data(self.db_path)
        client = TestClient(create_app(self.db_path))

        self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(client.get("/docs").status_code, 200)
        self.assertEqual(client.get("/api/v1/health").status_code, 200)
        self.assertEqual(client.get("/api/v1/benchmarks?country_code=UK").status_code, 200)
        self.assertEqual(client.get("/api/v1/cities/purchasing-power").status_code, 200)

        resp = client.post(
            "/api/v1/compare",
            json={
                "role_family": "data_engineering",
                "seniority": "junior",
                "offers": [
                    {"label": "Northampton", "city_id": "northampton-uk", "base_salary_local": 36000},
                    {"label": "London", "city_id": "london-uk", "base_salary_local": 48000},
                ],
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()["ranked_offers"]), 2)


if __name__ == "__main__":
    unittest.main()

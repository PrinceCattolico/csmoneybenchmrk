# Salary-Bench-API

[![Tests](https://github.com/PrinceCattolico/Salary-Bench-API/actions/workflows/tests.yml/badge.svg)](https://github.com/PrinceCattolico/Salary-Bench-API/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite / PostgreSQL](https://img.shields.io/badge/SQL-SQLite%20%7C%20PostgreSQL-003B57?logo=sqlite&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-111111)
[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/PrinceCattolico/Salary-Bench-API)

A Python, FastAPI, and SQL compensation warehouse that ingests tech salary CSVs, computes `PERCENT_RANK()`, `NTILE(4)`, and cost-of-living purchasing-power rankings in SQL, and compares job offers side by side through REST endpoints and Swagger `/docs`.

![Salary-Bench-API Dashboard](docs/dashboard.png)

## What It Does

- **Currency & COL normalization (`sql/schema.sql`):** `v_salary_normalized` joins `salary_records`, `cities`, and `exchange_rates` to compute local gross, USD equivalent, COL-adjusted USD purchasing power, estimated net pay, role `PERCENT_RANK()`, and `NTILE(4)` quartiles.
- **CSV ETL pipeline with audit logging (`salary_bench/db.py`):** Validates rows from CSV files, deduplicates via SHA-256 fingerprints, and records every run in `etl_runs`.
- **FastAPI REST API + OpenAPI docs (`salary_bench/api.py`):** Interactive Swagger UI at `/docs`, typed Pydantic v2 models, benchmark filtering, SQL analytics endpoints, and a `POST /api/v1/compare` offer comparator.
- **Docker Compose ready:** Runs locally on SQLite out of the box or alongside PostgreSQL 16 via `docker compose up`.

## Quick Start

```bash
git clone https://github.com/PrinceCattolico/Salary-Bench-API.git
cd Salary-Bench-API

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Initialize and load the UK/US/EU benchmark dataset:

```bash
python -m salary_bench init
python -m salary_bench seed
```

### Start FastAPI & Swagger `/docs`

```bash
python -m salary_bench serve
# Dashboard:    http://127.0.0.1:8000
# Swagger docs: http://127.0.0.1:8000/docs
```

### CLI & ETL Usage

```bash
# Ingest a CSV dataset with automatic deduplication & audit logging
python -m salary_bench ingest --csv data/sample_import.csv

# Query normalized benchmarks by role, level, or country
python -m salary_bench benchmarks --role data_engineering --country UK

# Rank cities by COL-adjusted purchasing power
python -m salary_bench cities

# Compare two offers side by side
python -m salary_bench compare \
  --city-a northampton-uk --salary-a 42000 \
  --city-b london-uk --salary-b 58000 \
  --role data_engineering --level mid

# Export normalized benchmarks to CSV
python -m salary_bench export --out exports/salary_benchmarks.csv
```

### API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/docs` | Interactive OpenAPI / Swagger documentation |
| `GET` | `/api/v1/benchmarks` | Filter normalized benchmarks (`role_family`, `seniority`, `country_code`, `work_mode`) |
| `GET` | `/api/v1/roles/summary` | Min / Avg / Max / COL-adjusted compensation by role & seniority |
| `GET` | `/api/v1/cities/purchasing-power` | `DENSE_RANK()` purchasing-power leaderboard across cities |
| `GET` | `/api/v1/work-modes` | Remote vs. hybrid vs. onsite compensation breakdown |
| `POST` | `/api/v1/compare` | Rank 2–6 job offers by net pay, post-rent savings, COL-adjusted USD, and percentile |
| `POST` | `/api/v1/records` | Insert a new validated salary benchmark record |
| `GET` | `/api/v1/etl/runs` | View CSV ETL ingestion audit history |

## Docker

```bash
docker compose up --build
```

## Configuration

Copy `.env.example` to `.env` to override `SALARY_BENCH_DB_PATH`, `DATABASE_URL`, or `API_PORT`.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).

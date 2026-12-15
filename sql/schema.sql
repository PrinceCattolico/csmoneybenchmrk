-- Salary-Bench-API Relational Schema (SQLite / PostgreSQL compatible)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS exchange_rates (
    currency    TEXT PRIMARY KEY,
    usd_rate    REAL NOT NULL CHECK (usd_rate > 0),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS cities (
    city_id                 TEXT PRIMARY KEY,
    city_name               TEXT NOT NULL,
    country_code            TEXT NOT NULL,
    currency                TEXT NOT NULL,
    col_index               REAL NOT NULL CHECK (col_index > 0), -- 100.0 = NYC baseline
    avg_1br_rent_monthly    REAL NOT NULL CHECK (avg_1br_rent_monthly >= 0),
    effective_tax_rate_mid  REAL NOT NULL CHECK (effective_tax_rate_mid >= 0 AND effective_tax_rate_mid < 1),
    FOREIGN KEY (currency) REFERENCES exchange_rates(currency)
);

CREATE TABLE IF NOT EXISTS salary_records (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    fingerprint         TEXT NOT NULL UNIQUE,
    role_title          TEXT NOT NULL,
    role_family         TEXT NOT NULL,
    seniority           TEXT NOT NULL CHECK (seniority IN ('junior', 'mid', 'senior', 'staff')),
    city_id             TEXT NOT NULL,
    base_salary_local   REAL NOT NULL CHECK (base_salary_local > 0),
    bonus_local         REAL NOT NULL DEFAULT 0 CHECK (bonus_local >= 0),
    equity_annual_local REAL NOT NULL DEFAULT 0 CHECK (equity_annual_local >= 0),
    currency            TEXT NOT NULL,
    work_mode           TEXT NOT NULL CHECK (work_mode IN ('remote', 'hybrid', 'onsite')),
    source_name         TEXT NOT NULL DEFAULT 'seed',
    recorded_year       INTEGER NOT NULL DEFAULT 2026,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (city_id) REFERENCES cities(city_id),
    FOREIGN KEY (currency) REFERENCES exchange_rates(currency)
);

CREATE TABLE IF NOT EXISTS etl_runs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name     TEXT NOT NULL,
    rows_read       INTEGER NOT NULL DEFAULT 0,
    rows_inserted   INTEGER NOT NULL DEFAULT 0,
    rows_skipped    INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'completed',
    ran_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_salary_role ON salary_records(role_family, seniority);
CREATE INDEX IF NOT EXISTS idx_salary_city ON salary_records(city_id, work_mode);

-- View: Currency-normalized compensation with COL purchasing power, PERCENT_RANK(), and NTILE(4)
CREATE VIEW IF NOT EXISTS v_salary_normalized AS
WITH base_calc AS (
    SELECT
        sr.id,
        sr.role_title,
        sr.role_family,
        sr.seniority,
        sr.city_id,
        c.city_name,
        c.country_code,
        c.col_index,
        c.avg_1br_rent_monthly,
        c.effective_tax_rate_mid,
        sr.work_mode,
        sr.currency,
        sr.base_salary_local,
        sr.bonus_local,
        sr.equity_annual_local,
        (sr.base_salary_local + sr.bonus_local + sr.equity_annual_local) AS total_comp_local,
        ROUND((sr.base_salary_local + sr.bonus_local + sr.equity_annual_local) * er.usd_rate, 2) AS total_comp_usd,
        sr.source_name,
        sr.recorded_year
    FROM salary_records sr
    JOIN cities c ON c.city_id = sr.city_id
    JOIN exchange_rates er ON er.currency = sr.currency
)
SELECT
    id,
    role_title,
    role_family,
    seniority,
    city_id,
    city_name,
    country_code,
    col_index,
    work_mode,
    currency,
    ROUND(base_salary_local, 2) AS base_salary_local,
    ROUND(total_comp_local, 2) AS total_comp_local,
    total_comp_usd,
    ROUND(total_comp_usd * (100.0 / col_index), 2) AS col_adjusted_usd,
    ROUND(total_comp_local * (1.0 - effective_tax_rate_mid), 2) AS est_net_local,
    ROUND(
        PERCENT_RANK() OVER (
            PARTITION BY role_family, seniority
            ORDER BY total_comp_usd ASC
        ) * 100.0,
        1
    ) AS role_percentile,
    NTILE(4) OVER (
        PARTITION BY role_family
        ORDER BY total_comp_usd ASC
    ) AS comp_quartile,
    ROUND(
        AVG(total_comp_usd) OVER (PARTITION BY role_family, seniority),
        2
    ) AS peer_avg_usd,
    source_name,
    recorded_year
FROM base_calc;

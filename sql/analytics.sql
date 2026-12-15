-- Reusable SQL Analytics Queries for Salary-Bench-API

-- [query: role_percentile_summary]
-- Computes sample size, min, avg, max, and COL-adjusted avg compensation per role & seniority
SELECT
    role_family,
    seniority,
    COUNT(*) AS sample_count,
    ROUND(MIN(total_comp_usd), 0) AS min_usd,
    ROUND(AVG(total_comp_usd), 0) AS avg_usd,
    ROUND(MAX(total_comp_usd), 0) AS max_usd,
    ROUND(AVG(col_adjusted_usd), 0) AS avg_col_adjusted_usd
FROM v_salary_normalized
GROUP BY role_family, seniority
ORDER BY role_family ASC,
    CASE seniority
        WHEN 'junior' THEN 1
        WHEN 'mid' THEN 2
        WHEN 'senior' THEN 3
        ELSE 4
    END ASC;

-- [query: city_purchasing_power]
-- Ranks cities by real COL-adjusted purchasing power using DENSE_RANK()
SELECT
    city_id,
    city_name,
    country_code,
    col_index,
    COUNT(*) AS records,
    ROUND(AVG(total_comp_usd), 0) AS avg_raw_usd,
    ROUND(AVG(col_adjusted_usd), 0) AS avg_col_adjusted_usd,
    ROUND(AVG(col_adjusted_usd) - AVG(total_comp_usd), 0) AS col_bonus_usd,
    DENSE_RANK() OVER (ORDER BY AVG(col_adjusted_usd) DESC) AS purchasing_power_rank
FROM v_salary_normalized
GROUP BY city_id, city_name, country_code, col_index
ORDER BY purchasing_power_rank ASC, avg_col_adjusted_usd DESC;

-- [query: remote_vs_onsite_gap]
-- Compares raw vs COL-adjusted compensation across remote, hybrid, and onsite roles
SELECT
    work_mode,
    COUNT(*) AS records,
    ROUND(AVG(total_comp_usd), 0) AS avg_raw_usd,
    ROUND(AVG(col_adjusted_usd), 0) AS avg_col_adjusted_usd,
    ROUND(AVG(role_percentile), 1) AS avg_role_percentile
FROM v_salary_normalized
GROUP BY work_mode
ORDER BY avg_col_adjusted_usd DESC;

-- [query: top_quartile_benchmarks]
-- Lists top-quartile (NTILE(4) = 4) roles ordered by COL-adjusted purchasing power
SELECT
    id,
    role_title,
    role_family,
    seniority,
    city_name,
    country_code,
    work_mode,
    currency,
    total_comp_local,
    total_comp_usd,
    col_adjusted_usd,
    role_percentile
FROM v_salary_normalized
WHERE comp_quartile = 4
ORDER BY col_adjusted_usd DESC
LIMIT 15;

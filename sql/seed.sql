-- Sample UK, US, and EU tech salary & cost-of-living benchmark dataset

INSERT OR IGNORE INTO exchange_rates (currency, usd_rate) VALUES
('USD', 1.00),
('GBP', 1.27),
('EUR', 1.08);

INSERT OR IGNORE INTO cities (city_id, city_name, country_code, currency, col_index, avg_1br_rent_monthly, effective_tax_rate_mid) VALUES
('northampton-uk', 'Northampton',   'UK', 'GBP',  52.0,  950, 0.24),
('london-uk',      'London',        'UK', 'GBP',  84.0, 2250, 0.29),
('manchester-uk',  'Manchester',    'UK', 'GBP',  60.0, 1250, 0.26),
('edinburgh-uk',   'Edinburgh',     'UK', 'GBP',  64.0, 1350, 0.27),
('bristol-uk',     'Bristol',       'UK', 'GBP',  63.0, 1380, 0.26),
('austin-us',      'Austin',        'US', 'USD',  72.0, 1750, 0.22),
('seattle-us',     'Seattle',       'US', 'USD',  86.0, 2350, 0.24),
('nyc-us',         'New York',      'US', 'USD', 100.0, 3600, 0.31),
('sf-us',          'San Francisco', 'US', 'USD',  98.0, 3300, 0.32),
('berlin-de',      'Berlin',        'DE', 'EUR',  66.0, 1400, 0.36),
('amsterdam-nl',   'Amsterdam',     'NL', 'EUR',  77.0, 1950, 0.35),
('dublin-ie',      'Dublin',        'IE', 'EUR',  80.0, 2100, 0.33);

INSERT OR IGNORE INTO salary_records (
    fingerprint, role_title, role_family, seniority, city_id,
    base_salary_local, bonus_local, equity_annual_local, currency, work_mode, source_name, recorded_year
) VALUES
-- Junior roles
('seed-01', 'Junior Python Developer',       'software_engineering', 'junior', 'northampton-uk',  32000,  1500,     0, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-02', 'Graduate Software Engineer',    'software_engineering', 'junior', 'london-uk',       46000,  4000,  2000, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-03', 'Junior Backend Engineer',       'software_engineering', 'junior', 'manchester-uk',   36000,  2000,     0, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-04', 'Junior Software Engineer',      'software_engineering', 'junior', 'austin-us',       88000,  5000,  6000, 'USD', 'hybrid', 'us-comp-bench',  2026),
('seed-05', 'Software Engineer I',           'software_engineering', 'junior', 'seattle-us',     108000,  8000, 15000, 'USD', 'hybrid', 'us-comp-bench',  2026),
('seed-06', 'Junior Python Engineer',        'software_engineering', 'junior', 'berlin-de',       52000,  2000,     0, 'EUR', 'remote', 'eu-tech-survey', 2026),

('seed-07', 'Junior Data Engineer',          'data_engineering',     'junior', 'northampton-uk',  34000,  1500,     0, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-08', 'Junior Data Engineer',          'data_engineering',     'junior', 'london-uk',       48000,  3500,  1500, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-09', 'Associate Data Engineer',       'data_engineering',     'junior', 'manchester-uk',   38000,  2000,     0, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-10', 'Data Engineer I',               'data_engineering',     'junior', 'austin-us',       92000,  6000,  5000, 'USD', 'remote', 'us-comp-bench',  2026),
('seed-11', 'Junior Analytics Engineer',     'data_engineering',     'junior', 'amsterdam-nl',    56000,  3000,     0, 'EUR', 'hybrid', 'eu-tech-survey', 2026),

('seed-12', 'Junior Data Analyst',           'data_analytics',       'junior', 'northampton-uk',  29000,  1000,     0, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-13', 'Data Analyst',                  'data_analytics',       'junior', 'london-uk',       41000,  2500,     0, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-14', 'SQL Data Analyst',              'data_analytics',       'junior', 'bristol-uk',      33000,  1500,     0, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-15', 'Associate Data Analyst',        'data_analytics',       'junior', 'austin-us',       76000,  4000,     0, 'USD', 'remote', 'us-comp-bench',  2026),

-- Mid-level roles
('seed-16', 'Python Backend Developer',      'software_engineering', 'mid',    'northampton-uk',  48000,  3000,     0, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-17', 'Software Engineer',             'software_engineering', 'mid',    'london-uk',       72000,  7000,  8000, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-18', 'Backend Python Engineer',       'software_engineering', 'mid',    'manchester-uk',   56000,  4000,  2000, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-19', 'Software Engineer II',          'software_engineering', 'mid',    'seattle-us',     142000, 14000, 28000, 'USD', 'hybrid', 'us-comp-bench',  2026),
('seed-20', 'Software Engineer II',          'software_engineering', 'mid',    'nyc-us',         152000, 18000, 30000, 'USD', 'onsite', 'us-comp-bench',  2026),
('seed-21', 'Backend Engineer',              'software_engineering', 'mid',    'dublin-ie',       76000,  6000,  8000, 'EUR', 'hybrid', 'eu-tech-survey', 2026),

('seed-22', 'Data Engineer',                 'data_engineering',     'mid',    'northampton-uk',  52000,  3500,     0, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-23', 'Data Engineer',                 'data_engineering',     'mid',    'london-uk',       76000,  8000,  6000, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-24', 'Analytics Engineer',            'data_engineering',     'mid',    'edinburgh-uk',    58000,  4000,  2000, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-25', 'Data Engineer II',              'data_engineering',     'mid',    'austin-us',      128000, 12000, 15000, 'USD', 'remote', 'us-comp-bench',  2026),
('seed-26', 'Data Platform Engineer',        'data_engineering',     'mid',    'nyc-us',         148000, 15000, 22000, 'USD', 'hybrid', 'us-comp-bench',  2026),
('seed-27', 'Data Engineer',                 'data_engineering',     'mid',    'berlin-de',       74000,  5000,  4000, 'EUR', 'hybrid', 'eu-tech-survey', 2026),

('seed-28', 'Data Analyst',                  'data_analytics',       'mid',    'manchester-uk',   44000,  2500,     0, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-29', 'Product Data Analyst',          'data_analytics',       'mid',    'london-uk',       58000,  5000,  2000, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-30', 'Senior-Track BI Analyst',       'data_analytics',       'mid',    'seattle-us',     110000,  9000,  8000, 'USD', 'remote', 'us-comp-bench',  2026),

-- Senior roles
('seed-31', 'Senior Python Engineer',        'software_engineering', 'senior', 'london-uk',       98000, 12000, 18000, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-32', 'Senior Backend Engineer',       'software_engineering', 'senior', 'edinburgh-uk',    78000,  7000,  6000, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-33', 'Senior Software Engineer',      'software_engineering', 'senior', 'sf-us',          192000, 24000, 55000, 'USD', 'hybrid', 'us-comp-bench',  2026),
('seed-34', 'Senior Software Engineer',      'software_engineering', 'senior', 'austin-us',      168000, 18000, 32000, 'USD', 'remote', 'us-comp-bench',  2026),
('seed-35', 'Senior Data Engineer',          'data_engineering',     'senior', 'london-uk',       96000, 11000, 14000, 'GBP', 'hybrid', 'uk-tech-survey', 2026),
('seed-36', 'Senior Data Engineer',          'data_engineering',     'senior', 'bristol-uk',      76000,  6000,  4000, 'GBP', 'remote', 'uk-tech-survey', 2026),
('seed-37', 'Senior Data Engineer',          'data_engineering',     'senior', 'seattle-us',     176000, 20000, 40000, 'USD', 'hybrid', 'us-comp-bench',  2026),
('seed-38', 'Senior Data Engineer',          'data_engineering',     'senior', 'amsterdam-nl',    95000,  8000, 10000, 'EUR', 'hybrid', 'eu-tech-survey', 2026);

INSERT INTO etl_runs (source_name, rows_read, rows_inserted, rows_skipped, status)
VALUES ('seed.sql', 38, 38, 0, 'completed');

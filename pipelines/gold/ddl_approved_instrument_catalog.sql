-- Gold: approved_instrument_catalog (WealthCopilot_Spec.md §3)
-- Curated list of firm-approved instruments with expense ratios and yield data.

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.approved_instrument_catalog (
  instrument_id STRING NOT NULL COMMENT 'Unique instrument identifier (e.g. EJ-LCAP)',
  instrument_name STRING NOT NULL COMMENT 'Full instrument display name',
  instrument_type STRING COMMENT 'MUTUAL_FUND | EQUITY | FIXED_INCOME | ETF | MONEY_MARKET',
  asset_class STRING COMMENT 'EQUITY | FIXED_INCOME | BALANCED | ALTERNATIVES | CASH',
  sub_category STRING COMMENT 'E.g. Large Cap, Small Cap, High Yield, Municipal',
  share_class STRING COMMENT 'Institutional | Class A | Class B | Class C',
  expense_ratio_pct DOUBLE COMMENT 'Annual gross expense ratio as percentage',
  current_yield_pct DOUBLE COMMENT 'Current yield or distribution rate',
  risk_rating STRING COMMENT 'Low | Moderate | High | Very High',
  approved_date DATE COMMENT 'Date approved by investment committee',
  is_active BOOLEAN DEFAULT true COMMENT 'Whether instrument is currently approved',
  updated_at TIMESTAMP DEFAULT current_timestamp()
)
USING DELTA
COMMENT 'Gold layer — firm-approved instruments with expense ratios and yield data for the Wealth Co-Pilot';

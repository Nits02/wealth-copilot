# Databricks notebook source
# MAGIC %md
# MAGIC # WC-03c: Silver — Chunked Mutual Fund Prospectus Text
# MAGIC
# MAGIC Output table ``silver_prospectus_chunks`` syncs to Mosaic AI Vector Search
# MAGIC index ``prospectus_vector_index`` (Step 2: ``vector_search/run_provision``).

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql import types as T

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "wealth_copilot_poc")
dbutils.widgets.text("chunk_size", "512")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
chunk_size = int(dbutils.widgets.get("chunk_size"))

bronze = f"{catalog}.{schema}.bronze_prospectus_documents"
silver = f"{catalog}.{schema}.silver_prospectus_chunks"

# COMMAND ----------

# Edward Jones mutual fund prospectus metadata (replace with PDF parse output)
fund_rows = [
    ("prospectus-001", "EJ-LCAP", "Edward Jones Large Cap Index Fund", "Institutional"),
    ("prospectus-002", "EJ-IBOND", "Edward Jones Core Bond Fund", "Class A"),
    ("prospectus-003", "EJ-BAL65", "Edward Jones Balanced 65/35 Portfolio Fund", "Class C"),
    ("prospectus-004", "EJ-SMCAP", "Edward Jones Small Cap Growth Fund", "Class A"),
    ("prospectus-005", "EJ-INTL", "Edward Jones International Equity Fund", "Institutional"),
    ("prospectus-006", "EJ-EM", "Edward Jones Emerging Markets Fund", "Class A"),
    ("prospectus-007", "EJ-HY", "Edward Jones High Yield Bond Fund", "Class B"),
    ("prospectus-008", "EJ-GOVT", "Edward Jones Government Bond Fund", "Institutional"),
    ("prospectus-009", "EJ-REIT", "Edward Jones Real Estate Index Fund", "Class A"),
    ("prospectus-010", "EJ-TECH", "Edward Jones Technology Sector Fund", "Institutional"),
    ("prospectus-011", "EJ-HLTH", "Edward Jones Healthcare Sector Fund", "Class A"),
    ("prospectus-012", "EJ-DIVI", "Edward Jones Dividend Income Fund", "Class C"),
    ("prospectus-013", "EJ-MUNI", "Edward Jones Municipal Bond Fund", "Class A"),
    ("prospectus-014", "EJ-MIDV", "Edward Jones Mid Cap Value Fund", "Institutional"),
    ("prospectus-015", "EJ-TSM", "Edward Jones Total Stock Market Fund", "Institutional"),
    ("prospectus-016", "EJ-TIPS", "Edward Jones Inflation Protected Securities Fund", "Class A"),
    ("prospectus-017", "EJ-STB", "Edward Jones Short Term Bond Fund", "Class A"),
    ("prospectus-018", "EJ-GLOB", "Edward Jones Global Allocation Fund", "Class C"),
    ("prospectus-019", "EJ-ENGY", "Edward Jones Energy Sector Fund", "Class A"),
    ("prospectus-020", "EJ-CONS", "Edward Jones Conservative Income Fund", "Class A"),
    ("prospectus-021", "EJ-AGGR", "Edward Jones Aggressive Growth Fund", "Institutional"),
    ("prospectus-022", "EJ-SP500", "Edward Jones S&P 500 Index Fund", "Institutional"),
    ("prospectus-023", "EJ-ESG", "Edward Jones ESG Sustainability Fund", "Class A"),
    ("prospectus-024", "EJ-MM", "Edward Jones Money Market Fund", "Institutional"),
    ("prospectus-025", "EJ-TD35", "Edward Jones Target Date 2035 Fund", "Class A"),
]

fund_schema = T.StructType(
    [
        T.StructField("document_id", T.StringType()),
        T.StructField("fund_symbol", T.StringType()),
        T.StructField("fund_name", T.StringType()),
        T.StructField("share_class", T.StringType()),
    ]
)
fund_meta = spark.createDataFrame(fund_rows, fund_schema)

# COMMAND ----------

# Fund-specific prospectus body text — swap for ai_parse / OCR output in production
_prospectus_text = {
    "EJ-LCAP": (
        "The Edward Jones Large Cap Index Fund seeks to replicate the performance of the S&P 500 Index by investing in large-capitalization U.S. equities. "
        "The fund maintains a fully replicated index strategy with a gross expense ratio of 0.04%. "
        "Principal risks include market risk, index tracking error, and concentration in the technology and healthcare sectors. "
        "Five-year annualized return: 12.3%. Minimum initial investment: $1,000."
    ),
    "EJ-IBOND": (
        "The Edward Jones Core Bond Fund invests primarily in investment-grade U.S. fixed-income securities including government, corporate, and mortgage-backed bonds. "
        "The fund targets an average duration of 5.5 years and a current yield of 4.2%. Gross expense ratio: 0.35%. "
        "Principal risks include interest rate risk, credit risk, and prepayment risk. "
        "Three-year annualized return: 1.8%. Suitable for moderate-risk income-focused investors."
    ),
    "EJ-BAL65": (
        "The Edward Jones Balanced 65/35 Portfolio Fund maintains a strategic allocation of 65% equities and 35% fixed income, rebalanced quarterly. "
        "Equity sleeve invests in diversified large- and mid-cap stocks; fixed income sleeve targets investment-grade bonds. "
        "Gross expense ratio: 0.55%. Risks include equity market volatility and interest rate movements. "
        "Five-year annualized return: 8.7%. Suitable for moderate growth-and-income investors."
    ),
    "EJ-SMCAP": (
        "The Edward Jones Small Cap Growth Fund invests in small-capitalization U.S. companies with above-average earnings growth potential. "
        "The fund focuses on innovative companies in technology, biotech, and consumer discretionary sectors. Gross expense ratio: 0.85%. "
        "Principal risks include higher volatility, liquidity risk, and company-specific risk. "
        "Three-year annualized return: 6.2%. Minimum initial investment: $1,000."
    ),
    "EJ-INTL": (
        "The Edward Jones International Equity Fund invests in equities of established companies in developed markets outside the United States, "
        "including Europe, Japan, and Australia. The fund uses a bottom-up stock selection process. Gross expense ratio: 0.65%. "
        "Principal risks include currency risk, geopolitical risk, and foreign regulatory risk. "
        "Five-year annualized return: 5.4%. Hedging may be used to manage currency exposure."
    ),
    "EJ-EM": (
        "The Edward Jones Emerging Markets Fund provides exposure to rapidly growing economies in Asia, Latin America, and Africa. "
        "The fund invests in equities of companies in China, India, Brazil, South Korea, and other developing nations. Gross expense ratio: 1.10%. "
        "Principal risks include political instability, currency devaluation, liquidity constraints, and limited regulatory oversight. "
        "Three-year annualized return: 3.8%. Higher risk-reward profile suitable for long-term investors."
    ),
    "EJ-HY": (
        "The Edward Jones High Yield Bond Fund invests in below-investment-grade corporate debt securities offering higher income potential. "
        "The fund targets bonds rated BB and B with an average yield-to-maturity of 7.5%. Gross expense ratio: 0.70%. "
        "Principal risks include credit default risk, interest rate risk, and lower liquidity compared to investment-grade bonds. "
        "Three-year annualized return: 4.6%. Distributions paid monthly."
    ),
    "EJ-GOVT": (
        "The Edward Jones Government Bond Fund invests exclusively in U.S. Treasury securities and government agency bonds. "
        "The fund offers capital preservation with government-backed credit quality. Average duration: 6.2 years. Gross expense ratio: 0.20%. "
        "Principal risks include interest rate risk and inflation erosion. Credit risk is minimal due to U.S. government backing. "
        "Three-year annualized return: 0.9%. Suitable for conservative investors seeking safety of principal."
    ),
    "EJ-REIT": (
        "The Edward Jones Real Estate Index Fund provides exposure to U.S. real estate investment trusts (REITs) across commercial, residential, and industrial property sectors. "
        "The fund tracks a diversified REIT index and offers quarterly dividend distributions. Gross expense ratio: 0.25%. "
        "Principal risks include real estate market downturns, interest rate sensitivity, and tenant vacancy risk. "
        "Five-year annualized return: 4.1%. Minimum initial investment: $1,000."
    ),
    "EJ-TECH": (
        "The Edward Jones Technology Sector Fund concentrates investments in U.S. technology companies including software, semiconductors, and cloud computing. "
        "Top holdings include leading mega-cap tech firms. Gross expense ratio: 0.45%. "
        "Principal risks include sector concentration, rapid technological change, and elevated valuation multiples. "
        "Five-year annualized return: 18.6%. Higher volatility suitable for growth-oriented investors."
    ),
    "EJ-HLTH": (
        "The Edward Jones Healthcare Sector Fund invests in pharmaceutical, biotechnology, medical device, and healthcare services companies. "
        "The fund targets both established large-cap healthcare leaders and innovative mid-cap biotech firms. Gross expense ratio: 0.60%. "
        "Principal risks include regulatory and approval risk, patent cliffs, and sector-specific volatility. "
        "Five-year annualized return: 9.1%. Suitable for investors seeking healthcare sector exposure."
    ),
    "EJ-DIVI": (
        "The Edward Jones Dividend Income Fund focuses on high-quality U.S. companies with a track record of consistent and growing dividend payments. "
        "The fund targets a current dividend yield of 3.5% with holdings in utilities, consumer staples, and financials. Gross expense ratio: 0.40%. "
        "Principal risks include dividend cut risk, interest rate competition, and value stock underperformance. "
        "Five-year annualized return: 7.3%. Quarterly distributions paid to shareholders."
    ),
    "EJ-MUNI": (
        "The Edward Jones Municipal Bond Fund invests in investment-grade municipal securities issued by U.S. states and local governments. "
        "Interest income is generally exempt from federal income tax. Average duration: 5.0 years. Gross expense ratio: 0.30%. "
        "Principal risks include credit risk of municipal issuers, interest rate risk, and call risk. "
        "Three-year annualized return: 2.1%. Suitable for tax-sensitive investors in higher tax brackets."
    ),
    "EJ-MIDV": (
        "The Edward Jones Mid Cap Value Fund invests in mid-capitalization U.S. companies trading below intrinsic value based on fundamental analysis. "
        "The fund targets companies with strong balance sheets, improving earnings, and attractive valuations. Gross expense ratio: 0.72%. "
        "Principal risks include value trap risk, mid-cap volatility, and sector rotation risk. "
        "Five-year annualized return: 8.9%. Suitable for growth-and-value investors."
    ),
    "EJ-TSM": (
        "The Edward Jones Total Stock Market Fund provides broad exposure to the entire U.S. equity market, spanning large-, mid-, and small-cap stocks. "
        "The fund tracks a total market index with approximately 3,500 holdings. Gross expense ratio: 0.03%. "
        "Principal risks include overall equity market risk. The fund offers maximum diversification across market capitalizations. "
        "Five-year annualized return: 11.8%. Minimum initial investment: $500."
    ),
    "EJ-TIPS": (
        "The Edward Jones Inflation Protected Securities Fund invests in U.S. Treasury Inflation-Protected Securities (TIPS) whose principal adjusts with CPI. "
        "The fund provides a real return above inflation. Average duration: 7.5 years. Gross expense ratio: 0.15%. "
        "Principal risks include interest rate risk and potential deflation reducing principal. "
        "Three-year annualized return: 2.5%. Suitable as an inflation hedge within a diversified portfolio."
    ),
    "EJ-STB": (
        "The Edward Jones Short Term Bond Fund invests in high-quality short-duration bonds with maturities of 1 to 3 years. "
        "The fund offers lower interest rate sensitivity than intermediate- or long-term bond funds. Average duration: 1.8 years. Gross expense ratio: 0.25%. "
        "Principal risks include credit risk and reinvestment risk. "
        "Three-year annualized return: 3.0%. Suitable for conservative investors or as a cash alternative."
    ),
    "EJ-GLOB": (
        "The Edward Jones Global Allocation Fund invests across global equities, bonds, and alternative assets with a flexible allocation strategy. "
        "Target allocation: 55% equities, 35% fixed income, 10% alternatives (REITs, commodities). Gross expense ratio: 0.80%. "
        "Principal risks include multi-asset class risk, currency fluctuation, and geopolitical exposure. "
        "Five-year annualized return: 6.5%. Suitable for investors seeking global diversification in a single fund."
    ),
    "EJ-ENGY": (
        "The Edward Jones Energy Sector Fund invests in companies engaged in oil and gas exploration, production, refining, and renewable energy. "
        "The fund provides exposure to traditional energy producers and emerging clean energy firms. Gross expense ratio: 0.55%. "
        "Principal risks include commodity price volatility, regulatory changes, and geopolitical supply disruptions. "
        "Three-year annualized return: 11.2%. Higher cyclical volatility; suitable for investors with commodity price conviction."
    ),
    "EJ-CONS": (
        "The Edward Jones Conservative Income Fund targets capital preservation and steady income through a portfolio of 80% investment-grade bonds and 20% dividend-paying equities. "
        "The fund emphasizes stability over growth with low portfolio turnover. Gross expense ratio: 0.38%. "
        "Principal risks include interest rate risk and modest equity exposure. "
        "Three-year annualized return: 3.5%. Suitable for retirees and risk-averse investors."
    ),
    "EJ-AGGR": (
        "The Edward Jones Aggressive Growth Fund targets maximum capital appreciation through a concentrated portfolio of high-growth U.S. equities. "
        "The fund overweights technology, consumer discretionary, and biotech sectors. Gross expense ratio: 0.95%. "
        "Principal risks include high volatility, concentration risk, and potential for significant short-term losses. "
        "Five-year annualized return: 15.4%. Suitable for investors with a long time horizon and high risk tolerance."
    ),
    "EJ-SP500": (
        "The Edward Jones S&P 500 Index Fund replicates the S&P 500 Index through full index replication of 500 large-cap U.S. stocks. "
        "The fund offers broad market exposure with very low costs. Gross expense ratio: 0.03%. "
        "Principal risks include market risk and concentration in top holdings. "
        "Five-year annualized return: 12.1%. Minimum initial investment: $500. Industry-leading low expense ratio."
    ),
    "EJ-ESG": (
        "The Edward Jones ESG Sustainability Fund applies environmental, social, and governance screening criteria to select responsible U.S. and international companies. "
        "The fund excludes fossil fuels, tobacco, and controversial weapons. Gross expense ratio: 0.50%. "
        "Principal risks include ESG-related exclusion reducing diversification and potential underperformance vs. broad indices. "
        "Three-year annualized return: 7.8%. Suitable for values-aligned investors."
    ),
    "EJ-MM": (
        "The Edward Jones Money Market Fund invests in short-term, high-quality money market instruments including Treasury bills, commercial paper, and certificates of deposit. "
        "The fund seeks to maintain a stable $1.00 NAV. Current 7-day yield: 4.8%. Gross expense ratio: 0.12%. "
        "Principal risks include credit risk and yield fluctuation. The fund is not FDIC-insured. "
        "Suitable for parking cash reserves and short-term liquidity needs."
    ),
    "EJ-TD35": (
        "The Edward Jones Target Date 2035 Fund provides a diversified, age-appropriate asset allocation that gradually shifts from equities to fixed income as the target retirement year approaches. "
        "Current allocation: 60% equities, 35% bonds, 5% alternatives. Glide path reaches 30% equity by 2035. Gross expense ratio: 0.48%. "
        "Principal risks include asset allocation risk and glide path assumptions. "
        "Five-year annualized return: 7.9%. Suitable for investors planning to retire around 2035."
    ),
}

bronze_df = spark.table(bronze).join(fund_meta, "document_id", "left")

# Build a lookup DataFrame for fund-specific prospectus text (serverless-compatible)
_text_rows = [(sym, text) for sym, text in _prospectus_text.items()]
_text_schema = T.StructType([
    T.StructField("_lookup_symbol", T.StringType()),
    T.StructField("_prospectus_body", T.StringType()),
])
_text_df = spark.createDataFrame(_text_rows, _text_schema)

bronze_df = (
    bronze_df
    .join(_text_df, bronze_df["fund_symbol"] == _text_df["_lookup_symbol"], "left")
    .withColumn(
        "full_text",
        F.coalesce(
            F.col("_prospectus_body"),
            F.concat(F.lit("Prospectus text for "), F.col("fund_symbol"), F.lit(". Investment objectives, risks, fees, and performance history apply.")),
        ),
    )
    .drop("_lookup_symbol", "_prospectus_body")
)

chunked = (
    bronze_df.withColumn("chunk_id", F.expr("uuid()"))
    .withColumn("chunk_text", F.substring("full_text", 1, chunk_size))
    .withColumn("processed_at", F.current_timestamp())
    .select(
        "document_id",
        "chunk_id",
        "fund_symbol",
        "fund_name",
        "share_class",
        "chunk_text",
        "ingested_at",
        "processed_at",
    )
)

# COMMAND ----------

(
    chunked.write.format("delta")
    .mode("overwrite")
    .option("mergeSchema", "true")
    .saveAsTable(silver)
)

# Required for Delta Sync Vector Search index
spark.sql(
    f"ALTER TABLE {silver} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)"
)

display(spark.table(silver).limit(10))

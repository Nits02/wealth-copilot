-- Silver: chunked mutual fund prospectus text (feeds prospectus_vector_index)
-- Enable CDF — required for Mosaic AI Vector Search Delta Sync

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.silver_prospectus_chunks (
  document_id STRING NOT NULL COMMENT 'Prospectus document identifier',
  chunk_id STRING NOT NULL COMMENT 'Primary key for vector index',
  fund_symbol STRING COMMENT 'Mutual fund ticker / symbol (e.g. EJFXX)',
  fund_name STRING COMMENT 'Fund legal name',
  share_class STRING COMMENT 'Share class (A, C, Institutional)',
  chunk_text STRING NOT NULL COMMENT 'Text chunk for embedding',
  ingested_at TIMESTAMP COMMENT 'Bronze ingest timestamp',
  processed_at TIMESTAMP DEFAULT current_timestamp()
)
USING DELTA
COMMENT 'Silver — chunked Edward Jones mutual fund prospectuses for Vector Search';

ALTER TABLE ${catalog}.${schema}.silver_prospectus_chunks
SET TBLPROPERTIES (delta.enableChangeDataFeed = true);

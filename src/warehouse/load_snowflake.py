import os
import snowflake.connector
import pandas as pd
import logging
from dotenv import load_dotenv
import boto3
from io import BytesIO
from snowflake.connector.pandas_tools import write_pandas

# =========================
# 1. ENV
# =========================
load_dotenv()

SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER")
SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD")
SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT")
SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE")
SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE")
SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA")
SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN")

# =========================
# 2. LOGGING
# =========================
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    filename="logs/snowflake.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

# =========================
# 3. MINIO
# =========================
s3 = boto3.client(
    "s3",
    endpoint_url="http://minio:9000",
    aws_access_key_id="admin",
    aws_secret_access_key="admin123456"
)

bucket = "crypto-gold"

def load_parquet(file_name):
    obj = s3.get_object(Bucket=bucket, Key=file_name)
    return pd.read_parquet(BytesIO(obj["Body"].read()))

# =========================
# 4. LOAD DATA
# =========================
dim_crypto = load_parquet("dim_crypto.parquet")
dim_date = load_parquet("dim_date.parquet")
dim_time = load_parquet("dim_time.parquet")
fact_crypto = load_parquet("fact_crypto_market.parquet")

# =========================
# 5. CLEAN — normalize to lowercase first for safe access
# =========================
def clean(df):
    df.columns = df.columns.str.strip().str.lower()
    return df

dim_crypto = clean(dim_crypto)
dim_date = clean(dim_date)
dim_time = clean(dim_time)
fact_crypto = clean(fact_crypto)

# FIX ID COLUMN (parquet from gold still has "id" in some runs)
if "id" in dim_crypto.columns:
    dim_crypto = dim_crypto.rename(columns={"id": "coin_gecko_id"})

# =========================
# 6. ALIGN COLUMNS then UPPERCASE for Snowflake
# =========================
dim_crypto = dim_crypto[[
    "crypto_id",
    "coin_gecko_id",
    "name",
    "symbol",
    "market_cap_rank"
]]

dim_date = dim_date[[
    "date_id",
    "full_date",
    "day",
    "month",
    "month_name",
    "quarter",
    "year",
    "week"
]]

# FULL_DATE fix: strip timezone then convert to plain Python date.
# write_pandas sends tz-aware datetimes as variant strings like
# "2026-05-14 00:00:00.000" which Snowflake can't cast to DATE.
dim_date["full_date"] = (
    pd.to_datetime(dim_date["full_date"])
    .dt.tz_localize(None)          # remove tz if present
    .dt.date                        # plain datetime.date → no time component
)

dim_time = dim_time[[
    "time_id",
    "hour",
    "minute"
]]

fact_crypto = fact_crypto[[
    "fact_id",
    "crypto_id",
    "date_id",
    "time_id",
    "current_price",
    "high_24h",
    "low_24h",
    "total_volume",
    "market_cap",
    "price_change_24h",
    "price_change_percentage_24h"
]]

# FORCE UPPERCASE — write_pandas matches df columns against Snowflake's
# uppercase identifiers. Lowercase columns get double-quoted and fail.
dim_crypto.columns = dim_crypto.columns.str.upper()
dim_date.columns = dim_date.columns.str.upper()
dim_time.columns = dim_time.columns.str.upper()
fact_crypto.columns = fact_crypto.columns.str.upper()

# =========================
# 7. SNOWFLAKE CONNECT
# =========================
conn = snowflake.connector.connect(
    user=SNOWFLAKE_USER,
    password=SNOWFLAKE_PASSWORD,
    account=SNOWFLAKE_ACCOUNT,
    warehouse=SNOWFLAKE_WAREHOUSE,
    role=SNOWFLAKE_ROLE
)

cursor = conn.cursor()

cursor.execute(f"CREATE DATABASE IF NOT EXISTS {SNOWFLAKE_DATABASE}")
cursor.execute(f"USE DATABASE {SNOWFLAKE_DATABASE}")

cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {SNOWFLAKE_SCHEMA}")
cursor.execute(f"USE SCHEMA {SNOWFLAKE_SCHEMA}")

# =========================
# 8. RESET TABLES
# =========================
for t in ["DIM_CRYPTO", "DIM_DATE", "DIM_TIME", "FACT_CRYPTO_MARKET"]:
    cursor.execute(f"DROP TABLE IF EXISTS {t}")

# =========================
# 9. CREATE TABLES
# =========================
cursor.execute("""
CREATE TABLE DIM_CRYPTO (
    CRYPTO_ID INT,
    COIN_GECKO_ID STRING,
    NAME STRING,
    SYMBOL STRING,
    MARKET_CAP_RANK INT
)
""")

cursor.execute("""
CREATE TABLE DIM_DATE (
    DATE_ID INT,
    FULL_DATE DATE,
    DAY INT,
    MONTH INT,
    MONTH_NAME STRING,
    QUARTER INT,
    YEAR INT,
    WEEK INT
)
""")

cursor.execute("""
CREATE TABLE DIM_TIME (
    TIME_ID INT,
    HOUR INT,
    MINUTE INT
)
""")

cursor.execute("""
CREATE TABLE FACT_CRYPTO_MARKET (
    FACT_ID INT,
    CRYPTO_ID INT,
    DATE_ID INT,
    TIME_ID INT,
    CURRENT_PRICE FLOAT,
    HIGH_24H FLOAT,
    LOW_24H FLOAT,
    TOTAL_VOLUME FLOAT,
    MARKET_CAP FLOAT,
    PRICE_CHANGE_24H FLOAT,
    PRICE_CHANGE_PERCENTAGE_24H FLOAT
)
""")

logger.info("Tables created")

# =========================
# 10. LOAD FUNCTION
# =========================
def load_table(df, table_name):
    df = df.dropna(how="all")
    # Ensure columns are uppercase — write_pandas must match Snowflake identifiers
    df.columns = df.columns.str.upper()

    success, nchunks, nrows, _ = write_pandas(
        conn,
        df,
        table_name.upper()
    )

    print(f"{table_name} => {nrows} rows")
    logger.info(f"{table_name} loaded => {nrows} rows")

# =========================
# 11. LOAD DATA
# =========================
load_table(dim_crypto, "DIM_CRYPTO")
load_table(dim_date, "DIM_DATE")
load_table(dim_time, "DIM_TIME")
load_table(fact_crypto, "FACT_CRYPTO_MARKET")

# =========================
# 12. VALIDATION
# =========================
for table in ["DIM_CRYPTO", "DIM_DATE", "DIM_TIME", "FACT_CRYPTO_MARKET"]:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    print(table, "=>", cursor.fetchone()[0])

# =========================
# 13. CLOSE
# =========================
cursor.close()
conn.close()

logger.info("PIPELINE SUCCESS")
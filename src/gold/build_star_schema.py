import os
import boto3
import pandas as pd
import logging
from io import BytesIO
from dotenv import load_dotenv

# =========================
# ENV
# =========================
load_dotenv()

endpoint = os.getenv("MINIO_ENDPOINT")
access_key = os.getenv("MINIO_ACCESS_KEY")
secret_key = os.getenv("MINIO_SECRET_KEY")

bucket_silver = os.getenv("MINIO_BUCKET_SILVER")
bucket_gold = os.getenv("MINIO_BUCKET_GOLD")

# =========================
# LOGGING
# =========================
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    filename="logs/gold.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

# =========================
# MINIO
# =========================
s3 = boto3.client(
    "s3",
    endpoint_url=f"http://{endpoint}",
    aws_access_key_id=access_key,
    aws_secret_access_key=secret_key
)

try:
    logger.info(" Début Gold Pipeline")

    # =========================
    # LIRE SILVER
    # =========================
    response = s3.list_objects_v2(Bucket=bucket_silver)

    if "Contents" not in response:
        raise Exception("Aucun fichier Silver trouvé")

    files = [
        obj["Key"]
        for obj in response["Contents"]
        if obj["Key"].endswith(".parquet")
    ]

    latest_file = sorted(files)[-1]

    logger.info(f"Lecture Silver : {latest_file}")

    obj = s3.get_object(Bucket=bucket_silver, Key=latest_file)
    df = pd.read_parquet(BytesIO(obj["Body"].read()))

    logger.info(f"Shape Silver : {df.shape}")

    # =========================
    # DATE TIME
    # =========================
    df["last_updated"] = pd.to_datetime(df["last_updated"])

    df["full_date"] = df["last_updated"].dt.normalize() 
    df["hour"] = df["last_updated"].dt.hour
    df["minute"] = df["last_updated"].dt.minute

    # =========================
    # DIM CRYPTO
    # =========================
    dim_crypto = (
        df[["id", "name", "symbol", "market_cap_rank"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    dim_crypto["crypto_id"] = range(1, len(dim_crypto) + 1)
    dim_crypto = dim_crypto.rename(columns={"id": "coin_gecko_id"})

    # =========================
    # DIM DATE
    # =========================
    dim_date = (
        df[["full_date"]]
        .drop_duplicates()
        .sort_values("full_date")
        .reset_index(drop=True)
    )

    dim_date["date_id"] = range(1, len(dim_date) + 1)

    dim_date["day"] = dim_date["full_date"].dt.day
    dim_date["month"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.month_name()
    dim_date["quarter"] = dim_date["full_date"].dt.quarter
    dim_date["year"] = dim_date["full_date"].dt.year
    dim_date["week"] = dim_date["full_date"].dt.isocalendar().week.astype(int)

    # =========================
    # DIM TIME
    # =========================
    dim_time = (
        df[["hour", "minute"]]
        .drop_duplicates()
        .sort_values(["hour", "minute"])
        .reset_index(drop=True)
    )

    dim_time["time_id"] = range(1, len(dim_time) + 1)

    # =========================
    # FACT
    # =========================
    fact = df.copy()

    fact = fact.merge(dim_crypto[["crypto_id", "coin_gecko_id"]],
                      left_on="id", right_on="coin_gecko_id", how="left")

    fact = fact.merge(dim_date[["date_id", "full_date"]],
                      on="full_date", how="left")

    fact = fact.merge(dim_time,
                      on=["hour", "minute"], how="left")

    # =========================
    # CHECK
    # =========================
    if fact["crypto_id"].isna().sum() > 0:
        raise Exception("crypto_id non résolu")
    if fact["date_id"].isna().sum() > 0:
        raise Exception("date_id non résolu")
    if fact["time_id"].isna().sum() > 0:
        raise Exception("time_id non résolu")

    # =========================
    # FACT FINAL
    # =========================
    fact["fact_id"] = range(1, len(fact) + 1)

    fact_crypto_market = fact[
        [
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
        ]
    ]

    # =========================
    # CREATE BUCKET
    # =========================
    try:
        s3.head_bucket(Bucket=bucket_gold)
    except:
        s3.create_bucket(Bucket=bucket_gold)

    # =========================
    # UPLOAD
    # =========================
    def upload(df, name):
        buffer = BytesIO()
        df.to_parquet(buffer, index=False)
        buffer.seek(0)

        s3.put_object(
            Bucket=bucket_gold,
            Key=name,
            Body=buffer.getvalue()
        )

    upload(dim_crypto, "dim_crypto.parquet")
    upload(dim_date, "dim_date.parquet")
    upload(dim_time, "dim_time.parquet")
    upload(fact_crypto_market, "fact_crypto_market.parquet")

    logger.info("Gold pipeline terminé avec succès")

except Exception as e:
    logger.error(f"Erreur Gold Pipeline: {str(e)}")
    raise
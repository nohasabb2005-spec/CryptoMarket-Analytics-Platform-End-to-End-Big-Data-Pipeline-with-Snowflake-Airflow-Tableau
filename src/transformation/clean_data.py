import os
import json
import boto3
import pandas as pd
import logging
from io import BytesIO
from datetime import datetime
from dotenv import load_dotenv
from pandas import json_normalize

# =========================
# ENV
# =========================
load_dotenv()

endpoint = os.getenv("MINIO_ENDPOINT")
access_key = os.getenv("MINIO_ACCESS_KEY")
secret_key = os.getenv("MINIO_SECRET_KEY")

bucket_bronze = os.getenv("MINIO_BUCKET_BRONZE")
bucket_silver = os.getenv("MINIO_BUCKET_SILVER")

# =========================
# LOGGING
# =========================
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    filename="logs/silver.log",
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
    logger.info("Début Silver Pipeline")

    # =========================
    # BRONZE READ
    # =========================
    response = s3.list_objects_v2(Bucket=bucket_bronze)

    if "Contents" not in response:
        raise Exception("Bucket Bronze vide")

    all_data = []

    for obj in response["Contents"]:
        key = obj["Key"]

        file_obj = s3.get_object(Bucket=bucket_bronze, Key=key)
        content = file_obj["Body"].read()

        data = json.loads(content.decode("utf-8"))
        all_data.extend(data)

    df = json_normalize(all_data)
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]

    # =========================
    # CLEAN
    # =========================
    df = df.drop_duplicates()

    if "current_price" in df.columns and "market_cap" in df.columns:
        df = df.dropna(subset=["current_price", "market_cap"])

    numeric_cols = [
        "current_price",
        "market_cap",
        "total_volume",
        "high_24h",
        "low_24h",
        "price_change_24h",
        "price_change_percentage_24h"
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(df[col].median())

    # =========================
    # DATE SAFE
    # =========================
    if "last_updated" in df.columns:
        df["last_updated"] = pd.to_datetime(df["last_updated"], errors="coerce")

        df["full_date"] = df["last_updated"].dt.date
        df["day"] = df["last_updated"].dt.day
        df["month"] = df["last_updated"].dt.month
        df["year"] = df["last_updated"].dt.year

    # =========================
    # OUTLIERS FIXED
    # =========================
    numeric_cols_df = df.select_dtypes(include=["number"]).columns

    for col in numeric_cols_df:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1

        lower = Q1 - 1.5 * IQR
        upper = Q3 + 1.5 * IQR

        n_outliers = ((df[col] < lower) | (df[col] > upper)).sum()

        logger.info(f"{col}: {n_outliers} outliers")

    # =========================
    # SAVE
    # =========================
    buffer = BytesIO()
    df.to_parquet(buffer, index=False)
    buffer.seek(0)

    file_name = f"crypto_silver_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.parquet"

    object_name = f"{datetime.now().year}/{datetime.now().month}/{datetime.now().day}/{file_name}"

    try:
        s3.head_bucket(Bucket=bucket_silver)
    except:
        s3.create_bucket(Bucket=bucket_silver)

    s3.put_object(
        Bucket=bucket_silver,
        Key=object_name,
        Body=buffer.getvalue()
    )

    logger.info("Silver pipeline OK")

except Exception as e:
    logger.error(f"Error Silver: {str(e)}")
    raise
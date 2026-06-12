import os
import json
import boto3
import pandas as pd
import logging
from io import BytesIO
from datetime import datetime
from dotenv import load_dotenv
from pandas import json_normalize
import matplotlib.pyplot as plt
import seaborn as sns

# =========================
# 1. CHARGER .ENV
# =========================
load_dotenv()

endpoint = os.getenv("MINIO_ENDPOINT")
access_key = os.getenv("MINIO_ACCESS_KEY")
secret_key = os.getenv("MINIO_SECRET_KEY")

bucket_bronze = os.getenv("MINIO_BUCKET_BRONZE")
bucket_silver = os.getenv("MINIO_BUCKET_SILVER")

# =========================
# 2. LOGGING
# =========================
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    filename="logs/silver.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

# =========================
# 3. CONNEXION MINIO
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
    # 4. LIRE BRONZE
    # =========================
    response = s3.list_objects_v2(Bucket=bucket_bronze)

    if "Contents" not in response:
        raise Exception("Bucket Bronze vide")

    all_data = []

    for obj in response["Contents"]:
        key = obj["Key"]

        logger.info(f"Lecture Bronze : {key}")

        file_obj = s3.get_object(Bucket=bucket_bronze, Key=key)
        content = file_obj["Body"].read()

        #  FIX IMPORTANT : decode + json
        data = json.loads(content.decode("utf-8"))

        all_data.extend(data)

    logger.info(f"Total records Bronze : {len(all_data)}")

    # =========================
    # 5. DATAFRAME (FIX JSON IMBRIQUÉ)
    # =========================
    df = json_normalize(all_data)

    # normalisation colonnes
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]

    logger.info(f"Shape brut: {df.shape}")
    logger.info(f"info brut: {df.info()}")
    logger.info(f"statistique brut: {df.describe()}")
    logger.info(f"valeurs manquantes brut: {df.isnull().sum()}")

    # =========================
    # 6. NETTOYAGE SILVER
    # =========================

    # suppression doublons
    df = df.drop_duplicates()

    # nettoyage ciblé (PAS dropna global)
    if "current_price" in df.columns and "market_cap" in df.columns:
        df = df.dropna(subset=["current_price", "market_cap"])

    # conversion types numériques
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

    # date
    if "last_updated" in df.columns:
        df["last_updated"] = pd.to_datetime(df["last_updated"], errors="coerce")
    

    logger.info(f"Shape après nettoyage: {df.shape}")
    cols_to_drop = [
    "roi",
    "roi.times",
    "roi.currency",
    "roi.percentage"
]

    df = df.drop(columns=cols_to_drop, errors="ignore")
    sns.histplot(df["max_supply"], kde=True)

    plt.show() 
    skew=df["max_supply"].skew()
    logger.info(f"skew:{skew}")
    df["max_supply"] = df["max_supply"].fillna(
    df["max_supply"].median()
)
    numeric_cols_fill = [
    "high_24h",
    "low_24h",
    "price_change_24h",
    "price_change_percentage_24h",
    "market_cap_change_24h",
    "market_cap_change_percentage_24h"
]

    for col in numeric_cols_fill:
        df[col] = df[col].fillna(df[col].median())
    logger.info(f"Shape après nettoyage: {df.shape}")
    logger.info(f"valeurs manquantes brut: {df.isnull().sum()}")

    numeric_cols = df.select_dtypes(include=["number"]).columns

    for col in numeric_cols:
       Q1 = df[col].quantile(0.25)
       Q3 = df[col].quantile(0.75)
       IQR = Q3 - Q1

       lower = Q1 - 1.5 * IQR
       upper = Q3 + 1.5 * IQR

       n_outliers = ((df[col] < lower) | (df[col] > upper)).sum()

    logger.info(f"{col}: {n_outliers} outliers")
    #conversion type date 
    date_cols = ["ath_date", "atl_date", "last_updated"]

    for col in date_cols:
       df[col] = pd.to_datetime(df[col], errors="coerce")
    df["full_date"] = df["last_updated"].dt.date
    df["day"] = df["last_updated"].dt.day
    df["month"] = df["last_updated"].dt.month
    df["month_name"] = df["last_updated"].dt.month_name()
    df["quarter"] = df["last_updated"].dt.quarter
    df["year"] = df["last_updated"].dt.year
    df["week"] = df["last_updated"].dt.isocalendar().week 
    df["hour"] = df["last_updated"].dt.hour
    df["minute"] = df["last_updated"].dt.minute
    logger.info(f"info des donnees: {df.head()}")
    # =========================
    # 7. PARQUET EN MEMOIRE
    # =========================
    buffer = BytesIO()
    df.to_parquet(buffer, index=False)
    buffer.seek(0)

    # =========================
    # 8. UPLOAD MINIO SILVER
    # =========================
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    file_name = f"crypto_silver_{timestamp}.parquet"
    object_name = f"{datetime.now().year}/{datetime.now().month}/{datetime.now().day}/{file_name}"

    # créer bucket si besoin
    try:
        s3.head_bucket(Bucket=bucket_silver)
    except:
        s3.create_bucket(Bucket=bucket_silver)
        logger.info("Bucket Silver créé")

    s3.put_object(
        Bucket=bucket_silver,
        Key=object_name,
        Body=buffer.getvalue()
    )

    logger.info(f"Silver stocké : {object_name}")
    logger.info("Pipeline Silver terminé avec succès")

except Exception as e:
    logger.error(f"Erreur Silver Pipeline : {str(e)}")
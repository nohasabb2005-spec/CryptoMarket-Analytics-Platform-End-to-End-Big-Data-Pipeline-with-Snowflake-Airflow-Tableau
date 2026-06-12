import requests
import json
import os
import logging
from datetime import datetime
from minio import Minio
from minio.error import S3Error
from dotenv import load_dotenv

# =========================
# 1. CHARGER .ENV
# =========================
load_dotenv()

endpoint = os.getenv("MINIO_ENDPOINT")
access_key = os.getenv("MINIO_ACCESS_KEY")
secret_key = os.getenv("MINIO_SECRET_KEY")
bucket_name = os.getenv("MINIO_BUCKET_BRONZE")
url = os.getenv("COINGECKO_URL")

# =========================
# 2. LOGGING
# =========================
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    filename="logs/bronze.log",
    filemode="a"
)

logger = logging.getLogger(__name__)

# =========================
# 3. CONFIG MINIO
# =========================
client = Minio(
    endpoint,
    access_key=access_key,
    secret_key=secret_key,
    secure=False
)

# =========================
# 4. COLLECTE API (5 PAGES)
# =========================
all_data = []

for page in range(1, 6):

    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 100,
        "page": page,
        "sparkline": False
    }

    try:
        logger.info(f"Appel API page {page}")

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        data = response.json()

        if not isinstance(data, list) or len(data) == 0:
            logger.warning(f"Aucune donnée page {page}")
            continue

        all_data.extend(data)

        logger.info(f"Page {page} OK | {len(data)} cryptos")

    except requests.exceptions.Timeout:
        logger.error(f"Timeout API page {page}")
        continue

    except requests.exceptions.RequestException as e:
        logger.error(f"Erreur API page {page} : {e}")
        continue

# =========================
# 5. SAUVEGARDE BRONZE LOCAL
# =========================
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
file_name = f"crypto_raw_{timestamp}.json"

os.makedirs("data/bronze", exist_ok=True)
file_path = os.path.join("data/bronze", file_name)

with open(file_path, "w", encoding="utf-8") as f:
    json.dump(all_data, f, indent=4)

logger.info(f"Fichier Bronze créé : {file_path}")

# =========================
# 6. UPLOAD MINIO
# =========================
try:
    if not client.bucket_exists(bucket_name):
        client.make_bucket(bucket_name)
        logger.info("Bucket Bronze créé")

    object_name = f"{datetime.now().year}/{datetime.now().month}/{datetime.now().day}/{file_name}"

    client.fput_object(
        bucket_name,
        object_name,
        file_path
    )

    logger.info(f"Upload MinIO réussi : {object_name}")

except S3Error as e:
    logger.error(f"Erreur MinIO : {e}")

except Exception as e:
    logger.error(f"Erreur upload MinIO : {e}")
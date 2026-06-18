# Crypto Data Pipeline

## Contexte du projet

Le marché des cryptomonnaies génère chaque jour des millions de données liées aux prix, volumes d'échange, capitalisations boursières et indicateurs de performance.

L'objectif de ce projet est de construire une plateforme Data complète permettant :

- Collecter automatiquement les données depuis CoinGecko
- Stocker les données dans une architecture Medallion
- Transformer et nettoyer les données
- Construire un Data Warehouse dimensionnel
- Charger les données dans Snowflake
- Visualiser les résultats dans Tableau
- Orchestrer le pipeline avec Apache Airflow

---

# Architecture du projet

```text
CoinGecko API
       │
       ▼
Bronze Layer (MinIO)
JSON brut
       │
       ▼
Silver Layer (MinIO)
Parquet nettoyé
       │
       ▼
Gold Layer (MinIO)
Star Schema
       │
       ▼
Snowflake
       │
       ▼
Tableau Dashboard
```

---

# Architecture Medallion

## Bronze Layer

Bucket :

```text
crypto-bronze
```

Contient :

```text
YYYY/MM/DD/raw.json
```

Données :

- JSON brut CoinGecko
- Aucune transformation
- Conservation historique

---

## Silver Layer

Bucket :

```text
crypto-silver
```

Contient :

```text
crypto_silver.parquet
```

Transformations :

- Suppression des doublons
- Gestion des valeurs manquantes
- Conversion des types
- Normalisation snake_case
- Conversion des dates

---

## Gold Layer

Bucket :

```text
crypto-gold
```

Contient :

```text
dim_crypto.parquet
dim_date.parquet
dim_time.parquet
fact_crypto_market.parquet
```

Cette couche matérialise le modèle dimensionnel utilisé pour l'analyse.

---

# Modèle Dimensionnel

## Star Schema

### Dimension Crypto

Table :

```sql
dim_crypto
```

| Colonne | Description |
|----------|------------|
| crypto_id | Clé primaire |
| coin_gecko_id | Identifiant CoinGecko |
| name | Nom crypto |
| symbol | Symbole |
| market_cap_rank | Rang market cap |

---

### Dimension Date

Table :

```sql
dim_date
```

| Colonne | Description |
|----------|------------|
| date_id | Clé primaire |
| full_date | Date |
| day | Jour |
| month | Mois |
| month_name | Nom du mois |
| quarter | Trimestre |
| year | Année |
| week | Semaine ISO |

---

### Dimension Temps

Table :

```sql
dim_time
```

| Colonne | Description |
|----------|------------|
| time_id | Clé primaire |
| hour | Heure |
| minute | Minute |

---

### Table de faits

Table :

```sql
fact_crypto_market
```

| Colonne | Description |
|----------|------------|
| fact_id | Clé primaire |
| crypto_id | FK vers dim_crypto |
| date_id | FK vers dim_date |
| time_id | FK vers dim_time |
| current_price | Prix actuel |
| high_24h | Plus haut prix 24h |
| low_24h | Plus bas prix 24h |
| total_volume | Volume échangé |
| market_cap | Capitalisation |
| price_change_24h | Variation prix |
| price_change_percentage_24h | Variation % |

---

# Technologies utilisées

## Data Engineering

- Python
- Pandas
- Boto3
- MinIO
- Apache Airflow
- Docker

## Data Warehouse

- Snowflake

## Business Intelligence

- Tableau

---

# Orchestration Airflow

DAG :

```text
crypto_dag
```

Pipeline :

```text
ingest_bronze
        >>
transform_silver
        >>
build_gold_model
        >>
load_snowflake
```

Fonctionnalités :

- Exécution quotidienne
- Retry automatique
- Logs centralisés
- Monitoring Airflow

---

# Installation

## Cloner le projet

```bash
git clone <repository>
cd Crypto_Data_Pipeline
```

## Lancer Docker

```bash
docker compose up -d
```

---

# Services disponibles

| Service | URL |
|-----------|------|
| Airflow | http://localhost:8080 |
| MinIO | http://localhost:9001 |
| PostgreSQL | localhost:5432 |

---

# Buckets MinIO

```text
crypto-bronze
crypto-silver
crypto-gold
```

---

# Snowflake

Base :

```text
CRYPTO_DB
```

Schema :

```text
CRYPTO_ANALYTICS
```

---

# Tableau

Visualisations :

- Evolution des prix
- Top cryptomonnaies
- Volume d'échange
- KPI Market Cap
- Heatmap des variations
- Analyse comparative

---

# Auteur

Nouhaila Sabbar

Projet Data Engineering & Data Analytics
Architecture Medallion + Snowflake + Airflow + Tableau
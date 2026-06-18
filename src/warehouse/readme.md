# Snowflake Layer – Chargement du Data Warehouse

## Objectif

Cette étape permet de charger les données de la couche Gold dans Snowflake afin de construire le Data Warehouse analytique.

Les tables dimensionnelles et la table de faits créées dans la couche Gold sont importées dans Snowflake pour être exploitées par les outils de Business Intelligence tels que Tableau.

---

## Source des données

**Bucket MinIO Source :**

```text
crypto-gold
```

**Format d'entrée :**

```text
Parquet
```

Tables récupérées :

```text
dim_crypto.parquet
dim_date.parquet
dim_time.parquet
fact_crypto_market.parquet
```

---

## Architecture

```text
CoinGecko API
      |
      v
Bronze (JSON)
      |
      v
Silver (Parquet)
      |
      v
Gold (Star Schema)
      |
      v
Snowflake Data Warehouse
      |
      v
Tableau Dashboard
```

---

## Étapes du pipeline

### 1. Connexion à MinIO

Le script établit une connexion au stockage objet MinIO afin de récupérer les fichiers Parquet de la couche Gold.

Bibliothèque utilisée :

```text
boto3
```

---

### 2. Chargement des fichiers Gold

Les fichiers suivants sont chargés dans des DataFrames Pandas :

| Fichier                    | Description                  |
| -------------------------- | ---------------------------- |
| dim_crypto.parquet         | Dimension des cryptomonnaies |
| dim_date.parquet           | Dimension temporelle (date)  |
| dim_time.parquet           | Dimension temporelle (heure) |
| fact_crypto_market.parquet | Table de faits               |

---

### 3. Nettoyage et standardisation

Avant le chargement dans Snowflake :

* suppression des espaces dans les noms de colonnes ;
* conversion des noms de colonnes en minuscules ;
* renommage automatique de certaines colonnes si nécessaire ;
* conversion des dates au format compatible Snowflake ;
* transformation finale des colonnes en majuscules.

Cette étape garantit la compatibilité avec la fonction `write_pandas()`.

---

### 4. Connexion à Snowflake

Le script se connecte à Snowflake à l'aide des paramètres stockés dans le fichier `.env`.

Variables utilisées :

```text
SNOWFLAKE_USER
SNOWFLAKE_PASSWORD
SNOWFLAKE_ACCOUNT
SNOWFLAKE_WAREHOUSE
SNOWFLAKE_DATABASE
SNOWFLAKE_SCHEMA
SNOWFLAKE_ROLE
```

---

### 5. Création de la base de données

Création automatique de :

```sql
CREATE DATABASE CRYPTO_DB;
```

si elle n'existe pas.

---

### 6. Création du schéma

Création automatique de :

```sql
CREATE SCHEMA CRYPTO_ANALYTICS;
```

si nécessaire.

---

### 7. Création des tables

Le pipeline recrée les tables du modèle dimensionnel.

#### DIM_CRYPTO

| Colonne         | Type   |
| --------------- | ------ |
| CRYPTO_ID       | INT    |
| COIN_GECKO_ID   | STRING |
| NAME            | STRING |
| SYMBOL          | STRING |
| MARKET_CAP_RANK | INT    |

---

#### DIM_DATE

| Colonne    | Type   |
| ---------- | ------ |
| DATE_ID    | INT    |
| FULL_DATE  | DATE   |
| DAY        | INT    |
| MONTH      | INT    |
| MONTH_NAME | STRING |
| QUARTER    | INT    |
| YEAR       | INT    |
| WEEK       | INT    |

---

#### DIM_TIME

| Colonne | Type |
| ------- | ---- |
| TIME_ID | INT  |
| HOUR    | INT  |
| MINUTE  | INT  |

---

#### FACT_CRYPTO_MARKET

| Colonne                     | Type  |
| --------------------------- | ----- |
| FACT_ID                     | INT   |
| CRYPTO_ID                   | INT   |
| DATE_ID                     | INT   |
| TIME_ID                     | INT   |
| CURRENT_PRICE               | FLOAT |
| HIGH_24H                    | FLOAT |
| LOW_24H                     | FLOAT |
| TOTAL_VOLUME                | FLOAT |
| MARKET_CAP                  | FLOAT |
| PRICE_CHANGE_24H            | FLOAT |
| PRICE_CHANGE_PERCENTAGE_24H | FLOAT |

---

### 8. Chargement des données

Le chargement est réalisé avec :

```python
write_pandas()
```

Cette fonction :

* crée automatiquement les fichiers temporaires ;
* transfère les données dans Snowflake ;
* optimise les performances d'insertion.

Tables chargées :

```text
DIM_CRYPTO
DIM_DATE
DIM_TIME
FACT_CRYPTO_MARKET
```

---

### 9. Validation

Après le chargement, le pipeline exécute :

```sql
SELECT COUNT(*)
```

sur chaque table afin de vérifier que toutes les données ont bien été importées.

Exemple :

```text
DIM_CRYPTO => 500 rows
DIM_DATE => 30 rows
DIM_TIME => 24 rows
FACT_CRYPTO_MARKET => 15000 rows
```

---

## Journalisation

Tous les événements sont enregistrés dans :

```text
logs/snowflake.log
```

Informations enregistrées :

* connexion Snowflake ;
* création des tables ;
* chargement des données ;
* validation ;
* erreurs éventuelles.

---

## Technologies utilisées

* Python
* Pandas
* Snowflake Connector Python
* write_pandas
* MinIO
* Boto3
* Logging

---

## Exécution

```bash
python src/warehouse/load_snowflake.py
```

---

## Résultat attendu

À la fin de l'exécution :

* les données Gold sont chargées dans Snowflake ;
* le modèle dimensionnel est entièrement disponible ;
* les tables sont prêtes pour l'analyse ;
* Tableau peut se connecter directement au Data Warehouse ;
* les dashboards analytiques peuvent être construits à partir des tables de faits et de dimensions.

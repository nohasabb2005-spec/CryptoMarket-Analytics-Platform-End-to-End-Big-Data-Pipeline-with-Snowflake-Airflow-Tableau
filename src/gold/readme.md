# Gold Layer – Construction du Modèle Dimensionnel

## Objectif

Cette étape implémente la couche **Gold** de l’architecture Medallion.

Les données nettoyées provenant de la couche Silver sont transformées en un modèle dimensionnel de type **Star Schema** afin de faciliter les analyses dans Snowflake et Tableau.

La couche Gold constitue la dernière couche du Data Lake avant le chargement dans le Data Warehouse.

---

## Source des données

**Bucket MinIO Source :**

```text
crypto-silver
```

**Format d'entrée :**

```text
Parquet
```

Le pipeline récupère automatiquement le fichier Silver le plus récent.

---

## Transformations réalisées

### 1. Lecture des données Silver

Le script :

* se connecte à MinIO via boto3 ;
* récupère le dernier fichier Parquet disponible ;
* charge les données dans un DataFrame Pandas.

---

### 2. Création de la dimension Crypto

Table :

```text
dim_crypto
```

Description :

Contient les informations descriptives de chaque cryptomonnaie.

Colonnes :

| Colonne         | Description                   |
| --------------- | ----------------------------- |
| crypto_id       | Clé primaire technique        |
| coin_gecko_id   | Identifiant CoinGecko         |
| name            | Nom de la cryptomonnaie       |
| symbol          | Symbole                       |
| market_cap_rank | Classement par capitalisation |

---

### 3. Création de la dimension Date

Table :

```text
dim_date
```

Description :

Dimension temporelle utilisée pour les analyses historiques.

Colonnes :

| Colonne    | Description   |
| ---------- | ------------- |
| date_id    | Clé primaire  |
| full_date  | Date complète |
| day        | Jour          |
| month      | Mois          |
| month_name | Nom du mois   |
| quarter    | Trimestre     |
| year       | Année         |
| week       | Semaine ISO   |

---

### 4. Création de la dimension Temps

Table :

```text
dim_time
```

Description :

Dimension permettant l'analyse horaire.

Colonnes :

| Colonne | Description  |
| ------- | ------------ |
| time_id | Clé primaire |
| hour    | Heure        |
| minute  | Minute       |

---

### 5. Construction de la table de faits

Table :

```text
fact_crypto_market
```

Description :

Table contenant les mesures financières des cryptomonnaies.

Colonnes :

| Colonne                     | Description              |
| --------------------------- | ------------------------ |
| fact_id                     | Clé primaire             |
| crypto_id                   | FK vers dim_crypto       |
| date_id                     | FK vers dim_date         |
| time_id                     | FK vers dim_time         |
| current_price               | Prix actuel              |
| high_24h                    | Plus haut prix sur 24h   |
| low_24h                     | Plus bas prix sur 24h    |
| total_volume                | Volume échangé           |
| market_cap                  | Capitalisation boursière |
| price_change_24h            | Variation de prix        |
| price_change_percentage_24h | Variation en pourcentage |

---

### 6. Vérification de l'intégrité référentielle

Avant la sauvegarde :

* vérification de la présence de tous les `crypto_id` ;
* vérification de la présence de tous les `date_id` ;
* vérification de la présence de tous les `time_id`.

Le pipeline s'arrête automatiquement si une clé étrangère n'est pas résolue.

---

## Stockage Gold

Bucket MinIO :

```text
crypto-gold
```

Fichiers générés :

```text
dim_crypto.parquet
dim_date.parquet
dim_time.parquet
fact_crypto_market.parquet
```

Format :

```text
Parquet
```

---

## Modèle Dimensionnel

Star Schema :

```text
                dim_crypto
                     |
                     |
                     |
dim_date ---- fact_crypto_market ---- dim_time
```

---

## Sortie attendue

À la fin de l'exécution :

* les dimensions sont créées ;
* la table de faits est générée ;
* les relations PK/FK sont validées ;
* les fichiers Parquet sont stockés dans MinIO ;
* les données sont prêtes pour le chargement dans Snowflake.

---

## Technologies utilisées

* Python
* Pandas
* Boto3
* MinIO
* Parquet
* Logging

---

## Exécution

```bash
python src/gold/build_star_schema.py
```

---

## Résultat

La couche Gold fournit un modèle analytique optimisé pour :

* Snowflake ;
* Tableau ;
* Reporting BI ;
* Analyse des performances des cryptomonnaies ;
* Étude de l'évolution des prix et volumes.

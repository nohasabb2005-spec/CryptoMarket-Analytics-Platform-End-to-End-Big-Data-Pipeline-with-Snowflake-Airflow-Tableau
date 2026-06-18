# Transformation Layer (Silver)

## Objectif

Cette étape représente la couche **Silver** de l'architecture Medallion.

Son objectif est de transformer les données brutes stockées dans la couche Bronze en données propres, structurées et exploitables pour la modélisation analytique.

Les données sont nettoyées, normalisées et sauvegardées au format Parquet afin d'améliorer les performances des traitements futurs.

---

# Source des données

Bucket source :

```text
crypto-bronze
```

Format :

```text
JSON
```

Les fichiers JSON sont récupérés depuis MinIO à l'aide de boto3.

---

# Fonctionnement

## 1. Chargement de la configuration

Lecture des variables d'environnement :

```env
MINIO_ENDPOINT
MINIO_ACCESS_KEY
MINIO_SECRET_KEY
MINIO_BUCKET_BRONZE
MINIO_BUCKET_SILVER
```

---

## 2. Connexion à MinIO

Connexion au Data Lake via boto3 :

```python
boto3.client("s3")
```

Cette connexion permet :

* Lire les données Bronze
* Écrire les données Silver

---

## 3. Lecture de la couche Bronze

Le pipeline :

* Liste tous les objets présents dans le bucket Bronze
* Télécharge chaque fichier JSON
* Décode le contenu
* Concatène l'ensemble des données dans une seule collection

Exemple :

```text
crypto-bronze/
 ├── 2026/06/15/raw.json
 ├── 2026/06/16/raw.json
 └── ...
```

---

## 4. Normalisation JSON

Les données JSON imbriquées sont aplaties avec :

```python
pandas.json_normalize()
```

Toutes les colonnes sont converties en :

```text
snake_case
```

Exemple :

```text
Current Price
```

devient :

```text
current_price
```

---

## 5. Nettoyage des données

### Suppression des doublons

```python
drop_duplicates()
```

---

### Gestion des valeurs manquantes

Les lignes sans :

* current_price
* market_cap

sont supprimées.

Pour les variables numériques :

```python
fillna(median)
```

Les valeurs manquantes sont remplacées par la médiane.

---

### Conversion des types

Les colonnes numériques sont converties :

```python
pd.to_numeric()
```

Colonnes concernées :

* current_price
* market_cap
* total_volume
* high_24h
* low_24h
* price_change_24h
* price_change_percentage_24h

---

## 6. Transformation des dates

La colonne :

```text
last_updated
```

est convertie au format datetime.

Des attributs temporels sont générés :

| Colonne   | Description   |
| --------- | ------------- |
| full_date | Date complète |
| day       | Jour          |
| month     | Mois          |
| year      | Année         |

Ces colonnes serviront à la construction des dimensions temporelles dans la couche Gold.

---

## 7. Analyse des valeurs aberrantes

Pour chaque variable numérique :

* Calcul du premier quartile (Q1)
* Calcul du troisième quartile (Q3)
* Calcul de l'Intervalle Interquartile (IQR)

Formule :

```text
IQR = Q3 - Q1
```

Détection :

```text
Valeur < Q1 - 1.5 × IQR
Valeur > Q3 + 1.5 × IQR
```

Le nombre d'outliers est enregistré dans les logs.

Aucune suppression n'est réalisée afin de conserver l'intégrité des données financières.

---

## 8. Conversion Parquet

Les données nettoyées sont converties en :

```text
Parquet
```

Avantages :

* Compression
* Lecture rapide
* Compatible Snowflake
* Compatible Data Lake

---

## 9. Stockage Silver

Bucket destination :

```text
crypto-silver
```

Organisation :

```text
crypto-silver/
└── YYYY/
    └── MM/
        └── DD/
            └── crypto_silver_timestamp.parquet
```

Exemple :

```text
crypto-silver/2026/06/16/crypto_silver_2026-06-16_14-30-00.parquet
```

---

# Structure des données Silver

Les données contiennent notamment :

| Champ                       | Description              |
| --------------------------- | ------------------------ |
| id                          | Identifiant CoinGecko    |
| symbol                      | Symbole                  |
| name                        | Nom de la crypto         |
| current_price               | Prix actuel              |
| market_cap                  | Capitalisation boursière |
| market_cap_rank             | Rang de capitalisation   |
| total_volume                | Volume échangé           |
| high_24h                    | Plus haut prix sur 24h   |
| low_24h                     | Plus bas prix sur 24h    |
| price_change_24h            | Variation absolue        |
| price_change_percentage_24h | Variation relative       |
| last_updated                | Date de mise à jour      |
| full_date                   | Date                     |
| day                         | Jour                     |
| month                       | Mois                     |
| year                        | Année                    |

---

# Logs

Fichier :

```text
logs/silver.log
```

Informations enregistrées :

* Début du pipeline
* Nombre d'enregistrements
* Colonnes détectées
* Valeurs manquantes
* Outliers détectés
* Sauvegarde Parquet
* Upload MinIO
* Erreurs éventuelles

---

# Technologies utilisées

* Python
* Pandas
* Boto3
* MinIO
* JSON
* Parquet
* Logging

---

# Résultat

Entrée :

```text
crypto-bronze/*.json
```

Sortie :

```text
crypto-silver/*.parquet
```

La couche Silver fournit des données propres, fiables et optimisées pour la construction du modèle dimensionnel de la couche Gold.

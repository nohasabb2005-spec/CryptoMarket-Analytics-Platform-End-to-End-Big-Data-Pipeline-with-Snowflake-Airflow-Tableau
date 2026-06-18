# Ingestion Layer (Bronze)

## Objectif

Cette étape constitue la couche **Bronze** de l'architecture Medallion.

Son rôle est de collecter les données brutes des cryptomonnaies depuis l'API CoinGecko et de les stocker sans modification afin de conserver une copie fidèle des données sources.

---

## Source de données

API utilisée :

- CoinGecko API

Endpoint :

```text
https://api.coingecko.com/api/v3/coins/markets
```

Paramètres :

| Paramètre | Valeur |
|------------|---------|
| vs_currency | usd |
| order | market_cap_desc |
| per_page | 100 |
| page | 1 à 5 |
| sparkline | false |

Le script récupère les 500 premières cryptomonnaies (5 pages × 100 cryptos).

---

## Fonctionnement

### 1. Chargement de la configuration

Lecture des variables d'environnement :

```env
MINIO_ENDPOINT
MINIO_ACCESS_KEY
MINIO_SECRET_KEY
MINIO_BUCKET_BRONZE
COINGECKO_URL
```

---

### 2. Connexion à CoinGecko

Le script interroge l'API CoinGecko via la bibliothèque `requests`.

Pour chaque page :

```python
requests.get(...)
```

Les données récupérées sont stockées dans une liste unique :

```python
all_data
```

---

### 3. Gestion des erreurs

Les erreurs suivantes sont prises en charge :

- Timeout API
- Erreurs HTTP
- Réponses invalides
- Problèmes de connexion

Les erreurs sont enregistrées dans les logs.

---

### 4. Sauvegarde locale

Les données brutes sont sauvegardées au format JSON :

```text
data/bronze/
```

Exemple :

```text
data/bronze/crypto_raw_2026-06-16_12-30-00.json
```

---

### 5. Stockage MinIO

Les données sont envoyées vers le bucket :

```text
crypto-bronze
```

Organisation des fichiers :

```text
crypto-bronze/
└── YYYY/
    └── MM/
        └── DD/
            └── crypto_raw_timestamp.json
```

Exemple :

```text
crypto-bronze/2026/6/16/crypto_raw_2026-06-16_12-30-00.json
```

---

## Structure des données collectées

Chaque enregistrement contient notamment :

| Champ | Description |
|---------|------------|
| id | Identifiant CoinGecko |
| symbol | Symbole crypto |
| name | Nom de la cryptomonnaie |
| current_price | Prix actuel |
| market_cap | Capitalisation boursière |
| market_cap_rank | Rang de capitalisation |
| total_volume | Volume échangé |
| high_24h | Plus haut prix sur 24h |
| low_24h | Plus bas prix sur 24h |
| price_change_24h | Variation de prix |
| price_change_percentage_24h | Variation en pourcentage |
| last_updated | Date de mise à jour |

---

## Logs

Fichier :

```text
logs/bronze.log
```

Informations enregistrées :

- Début de l'ingestion
- Nombre de cryptos récupérées
- Pages traitées
- Upload MinIO
- Erreurs API
- Erreurs MinIO

---

## Technologies utilisées

- Python
- Requests
- MinIO Python SDK
- JSON
- Logging
- Dotenv

---

## Résultat

Entrée :

```text
CoinGecko API
```

Sortie :

```text
crypto-bronze/YYYY/MM/DD/crypto_raw_timestamp.json
```

Cette couche sert de source unique de vérité pour les traitements Silver et permet de rejouer le pipeline à partir des données originales.
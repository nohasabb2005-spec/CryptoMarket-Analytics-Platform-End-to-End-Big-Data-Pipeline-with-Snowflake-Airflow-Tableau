# 📊 KPIs - Crypto Data Pipeline

## Objectif

Ces indicateurs permettent de suivre les performances des cryptomonnaies, d'identifier les tendances du marché et de comparer les actifs les plus performants.

---

## 1. Prix actuel (Current Price)

### Description

Prix actuel de la cryptomonnaie au moment de la collecte.

### Source

CoinGecko API → `current_price`

### Utilité

Suivre la valeur instantanée de chaque cryptomonnaie.

---

## 2. Market Cap

### Description

Capitalisation boursière totale de la cryptomonnaie.

### Source

CoinGecko API → `market_cap`

### Utilité

Mesurer l'importance d'une cryptomonnaie sur le marché.

---

## 3. Volume 24h

### Description

Montant total échangé durant les dernières 24 heures.

### Source

CoinGecko API → `total_volume`

### Utilité

Évaluer l'activité et la liquidité du marché.

---

## 4. Plus Haut 24h (High 24h)

### Description

Prix le plus élevé atteint durant les dernières 24 heures.

### Source

CoinGecko API → `high_24h`

### Utilité

Identifier les pics de performance récents.

---

## 5. Plus Bas 24h (Low 24h)

### Description

Prix le plus faible observé durant les dernières 24 heures.

### Source

CoinGecko API → `low_24h`

### Utilité

Mesurer les baisses et la volatilité du marché.

---

## 6. Variation de Prix 24h

### Description

Variation absolue du prix sur les dernières 24 heures.

### Source

CoinGecko API → `price_change_24h`

### Utilité

Identifier les gains ou pertes journalières.

---

## 7. Variation % 24h

### Description

Variation du prix exprimée en pourcentage sur les dernières 24 heures.

### Source

CoinGecko API → `price_change_percentage_24h`

### Utilité

Comparer facilement les performances entre cryptomonnaies.

---

## 8. Top Cryptos par Volume

### Description

Classement des cryptomonnaies selon leur volume d'échange sur 24 heures.

### Calcul

Tri décroissant sur `total_volume`.

### Utilité

Identifier les cryptomonnaies les plus actives du marché.

---

## 9. Top Cryptos par Croissance

### Description

Classement des cryptomonnaies selon leur variation de prix en pourcentage.

### Calcul

Tri décroissant sur `price_change_percentage_24h`.

### Utilité

Identifier les cryptomonnaies ayant enregistré les meilleures performances.

---

# Visualisations associées

| KPI                        | Type de visualisation |
| -------------------------- | --------------------- |
| Prix actuel                | KPI Card              |
| Market Cap                 | KPI Card              |
| Volume 24h                 | KPI Card              |
| Plus Haut 24h              | KPI Card              |
| Plus Bas 24h               | KPI Card              |
| Variation Prix 24h         | KPI Card              |
| Variation % 24h            | KPI Card              |
| Top Cryptos par Volume     | Bar Chart             |
| Top Cryptos par Croissance | Bar Chart             |

---

# Fréquence de mise à jour

* Source : CoinGecko API
* Collecte : Quotidienne
* Orchestration : Apache Airflow
* Stockage : MinIO (Bronze / Silver / Gold)
* Data Warehouse : Snowflake
* Visualisation : Tableau

# Airflow Layer – Orchestration du Pipeline

## Objectif

Cette étape permet d'automatiser l'exécution complète du pipeline de données Crypto à l'aide d'Apache Airflow.

Le DAG orchestre les différentes couches de l'architecture Medallion :

```text
Bronze → Silver → Gold → Snowflake
```

Chaque tâche est exécutée dans un ordre précis afin de garantir la cohérence et la qualité des données.

---

## Description du DAG

Nom du DAG :

```text
crypto_dag
```

Description :

```text
Pipeline Medallion Bronze-Silver-Gold avec Airflow
```

Planification :

```text
@daily
```

Le pipeline est exécuté automatiquement une fois par jour.

---

## Configuration du DAG

### Paramètres généraux

| Paramètre   | Valeur     |
| ----------- | ---------- |
| owner       | nouhaila   |
| retries     | 3          |
| retry_delay | 5 minutes  |
| catchup     | False      |
| start_date  | 01/01/2024 |
| schedule    | Daily      |

---

## Architecture du Workflow

```text
start_pipeline
       |
       v
ingest_bronze
       |
       v
transform_silver
       |
       v
build_gold_model
       |
       v
load_snowflake
```

---

## Tâche 1 : Start Pipeline

### Operator utilisé

```python
PythonOperator
```

### Fonction

```python
start_pipeline()
```

### Rôle

Cette tâche initialise le workflow et affiche un message de démarrage.

Message généré :

```text
Démarrage du pipeline Crypto Data
```

---

## Tâche 2 : Ingestion Bronze

### Operator utilisé

```python
BashOperator
```

### Script exécuté

```bash
python /opt/airflow/src/ingestion/fetch_coingecko.py
```

### Rôle

Cette étape :

* appelle l'API CoinGecko ;
* collecte les données des cryptomonnaies ;
* sauvegarde les données JSON brutes ;
* charge les fichiers dans le bucket MinIO Bronze.

### Sortie

```text
crypto-bronze/YYYY/MM/DD/crypto_raw_timestamp.json
```

---

## Tâche 3 : Transformation Silver

### Operator utilisé

```python
BashOperator
```

### Script exécuté

```bash
python /opt/airflow/src/transformation/clean_data.py
```

### Rôle

Cette étape :

* lit les données Bronze ;
* nettoie les données ;
* supprime les doublons ;
* convertit les types ;
* gère les valeurs manquantes ;
* produit un fichier Parquet optimisé.

### Sortie

```text
crypto-silver/YYYY/MM/DD/crypto_silver_timestamp.parquet
```

---

## Tâche 4 : Construction Gold

### Operator utilisé

```python
BashOperator
```

### Script exécuté

```bash
python /opt/airflow/src/gold/build_star_schema.py
```

### Rôle

Cette étape construit le modèle dimensionnel.

Tables générées :

```text
dim_crypto
dim_date
dim_time
fact_crypto_market
```

### Contrôles effectués

* résolution des clés étrangères ;
* intégrité référentielle ;
* validation du Star Schema.

### Sortie

```text
crypto-gold/
```

---

## Tâche 5 : Chargement Snowflake

### Operator utilisé

```python
BashOperator
```

### Script exécuté

```bash
python /opt/airflow/src/warehouse/load_snowflake.py
```

### Rôle

Cette étape :

* récupère les fichiers Gold ;
* crée la base de données Snowflake ;
* crée les tables du Data Warehouse ;
* charge les dimensions ;
* charge la table de faits ;
* valide le nombre de lignes chargées.

---

## Gestion des erreurs

Le DAG implémente un mécanisme de reprise automatique.

Configuration :

```python
retries = 3
retry_delay = 5 minutes
```

En cas d'échec :

* Airflow relance automatiquement la tâche ;
* les logs sont enregistrés ;
* l'exécution reprend à partir de la tâche en erreur.

---

## Monitoring Airflow

Airflow permet de suivre :

* l'état de chaque tâche ;
* le temps d'exécution ;
* les erreurs ;
* les relances automatiques ;
* l'historique des exécutions.

États possibles :

| État    | Description    |
| ------- | -------------- |
| success | tâche réussie  |
| running | tâche en cours |
| failed  | tâche échouée  |
| queued  | en attente     |
| skipped | ignorée        |

---

## Technologies utilisées

* Apache Airflow
* PythonOperator
* BashOperator
* Python
* MinIO
* Snowflake
* CoinGecko API

---

## Exécution du DAG

Activation :

```bash
airflow dags unpause crypto_dag
```

Déclenchement manuel :

```bash
airflow dags trigger crypto_dag
```

Liste des DAGs :

```bash
airflow dags list
```

---

## Résultat attendu

À la fin de l'exécution :

* les données sont collectées depuis CoinGecko ;
* les couches Bronze, Silver et Gold sont alimentées ;
* le Data Warehouse Snowflake est mis à jour ;
* les données sont prêtes pour l'analyse dans Tableau ;
* l'ensemble du pipeline est exécuté automatiquement sans intervention manuelle.

---

## Bénéfices de l'orchestration Airflow

* Automatisation complète du pipeline
* Exécution planifiée quotidienne
* Gestion des dépendances entre tâches
* Reprise automatique en cas d'échec
* Centralisation des logs
* Monitoring en temps réel
* Industrialisation du projet Data Engineering

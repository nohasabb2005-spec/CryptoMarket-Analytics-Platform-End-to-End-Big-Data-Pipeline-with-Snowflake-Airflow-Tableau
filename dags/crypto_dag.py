from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta

default_args = {
    "owner": "nouhaila",
    "retries": 3,
    "retry_delay": timedelta(minutes=5)
}

# Fonction Python simple
def start_pipeline():
    print("Démarrage du pipeline Crypto Data")

with DAG(
    dag_id="crypto_dag",
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    default_args=default_args,
    description="Pipeline Medallion Bronze-Silver-Gold avec Airflow"
) as dag:

    # PythonOperator
    start = PythonOperator(
        task_id="start_pipeline",
        python_callable=start_pipeline
    )

    # Bronze
    ingest_bronze = BashOperator(
        task_id="ingest_bronze",
        bash_command="python /opt/airflow/src/ingestion/fetch_coingecko.py"
    )

    # Silver
    transform_silver = BashOperator(
        task_id="transform_silver",
        bash_command="python /opt/airflow/src/transformation/clean_data.py"
    )

    # Gold
    build_gold_model = BashOperator(
        task_id="build_gold_model",
        bash_command="python /opt/airflow/src/gold/build_star_schema.py"
    )

    # Data Warehouse
    load_snowflake = BashOperator(
        task_id="load_snowflake",
        bash_command="python /opt/airflow/src/warehouse/load_snowflake.py"
    )

    # Dépendances
    start >> ingest_bronze >> transform_silver >> build_gold_model >> load_snowflake
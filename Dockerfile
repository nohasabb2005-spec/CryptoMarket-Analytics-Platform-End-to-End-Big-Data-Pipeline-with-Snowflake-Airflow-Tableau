FROM apache/airflow:2.9.3

USER root

RUN apt-get update && apt-get install -y \
    gcc g++ build-essential

USER airflow

COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt

COPY src /opt/airflow/src
ENV PYTHONPATH=/opt/airflow
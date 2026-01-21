# file: dags/advanced_example.py

from datetime import datetime, timedelta

from airflow.sdk import DAG, task
from airflow.sensors.filesystem import FileSensor

with DAG(
    dag_id="advanced_dag",
    start_date=datetime(2025, 1, 1),
    schedule=timedelta(days=1),
    catchup=False,
    tags=["example", "advanced"],
    default_args={
        "retries": 0,
        "retry_delay": timedelta(minutes=10),
    },
) as dag:

    wait_for_file = FileSensor(
        task_id="wait_for_file",
        filepath="/data/incoming/data_{{ ds_nodash }}.csv",
        poke_interval=60,
        timeout=60 * 60 * 3,  # 3 hours
    )

    @task
    def parse_file(filename: str):
        import pandas as pd

        df = pd.read_csv(filename)
        rows = list(range(len(df)))
        print(f"Found {len(df)} rows in {filename}")
        return rows

    @task
    def process_row(row_number: int, filename: str):
        print(f"Processing row {row_number} from file {filename}")
        # processing logic here

    parsed = parse_file("/data/incoming/data_{{ ds_nodash }}.csv")

    process_row.partial(
        filename="/data/incoming/data_{{ ds_nodash }}.csv"
    ).expand(
        row_number=parsed
    )

    wait_for_file >> parsed
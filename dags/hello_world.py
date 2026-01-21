from datetime import datetime, timedelta 
from airflow.sdk import DAG, task 

default_args = {
    "owner": "you",
    "depends_on_past": False, 
    "retries": 1, 
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="hello_world_dag",
    default_args=default_args,
    description="A simple Hello World DAG",
    schedule=timedelta(days=1),
    start_date=datetime(2026, 1, 1),
    catchup=False, 
    tags=["example", "basic"],
) as dag: 
    
    @task 
    def say_hello():
        print("Hello, Airflow!")
    
    hello = say_hello()
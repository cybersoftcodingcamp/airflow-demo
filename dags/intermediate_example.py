from datetime import datetime 
from airflow.sdk import DAG, task 
from airflow.exceptions import AirflowSkipException 

with DAG(
    dag_id="intermediate_dag", 
    start_date=datetime(2026, 1, 1), 
    schedule="@hourly", 
    catchup=False, 
    tags=["example", "intermediate"]
) as dag: 
    
    @task
    def generate_number(): 
        import random 
        return random.randint(1, 10)
    
    @task 
    def check_number(n: int): 
        if n < 5: 
            raise AirflowSkipException("Number too small: skipping downstream")
        return f"Number {n} is large enough"
    
    @task 
    def print_result(msg:str): 
        print(msg) 
        
    n = generate_number()
    result = check_number(n)
    print_result(result)
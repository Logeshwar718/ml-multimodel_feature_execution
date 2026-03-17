import pandas as pd
from datetime import datetime, timedelta
import os
import subprocess
import sys

# Add backend to path to import definitions if needed, 
# but we'll mostly use feast CLI and subprocess
REPO_PATH = "c:/Users/loges/OneDrive/Documents/Projects/dynamic-feature-execution-engine - Copy/backend/feature_store"
DATA_PATH = os.path.join(REPO_PATH, "data")
PARQUET_PATH = os.path.join(DATA_PATH, "user_stats.parquet")

def generate_demo_data():
    print("Generating demo data...")
    now = datetime.now()
    data = [
        {
            "user_id": 123,
            "age": 28.0,
            "browsing_time": 15.5,
            "purchase_count": 5,
            "purchase_history": 250.0,
            "device_type": 1,
            "location_score": 0.8,
            "event_timestamp": now - timedelta(hours=1),
            "created_timestamp": now
        },
        {
            "user_id": 456,
            "age": 42.0,
            "browsing_time": 5.0,
            "purchase_count": 1,
            "purchase_history": 50.0,
            "device_type": 0,
            "location_score": 0.3,
            "event_timestamp": now - timedelta(hours=1),
            "created_timestamp": now
        },
        {
            "user_id": 789,
            "age": 35.0,
            "browsing_time": 30.0,
            "purchase_count": 12,
            "purchase_history": 1200.0,
            "device_type": 1,
            "location_score": 1.0,
            "event_timestamp": now - timedelta(hours=1),
            "created_timestamp": now
        }
    ]
    df = pd.DataFrame(data)
    df.to_parquet(PARQUET_PATH)
    print(f"Parquet file saved to {PARQUET_PATH}")

def run_feast_commands():
    print("Running feast apply...")
    subprocess.run([sys.executable, "-m", "feast", "apply"], cwd=REPO_PATH, check=True)
    
    print("Running feast materialize-incremental...")
    end_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
    subprocess.run([sys.executable, "-m", "feast", "materialize-incremental", end_date], cwd=REPO_PATH, check=True)
    print("Feast store populated!")

if __name__ == "__main__":
    if not os.path.exists(DATA_PATH):
        os.makedirs(DATA_PATH)
    generate_demo_data()
    try:
        run_feast_commands()
    except Exception as e:
        print(f"Error running Feast commands: {e}")
        print("Make sure feast is installed and in your PATH.")

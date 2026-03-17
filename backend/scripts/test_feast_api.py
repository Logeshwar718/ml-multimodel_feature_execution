import os
from feast import FeatureStore
from datetime import datetime, timedelta
import pandas as pd

REPO_PATH = "c:/Users/loges/OneDrive/Documents/Projects/dynamic-feature-execution-engine - Copy/backend/feature_store"

def setup_with_api():
    print(f"Initializing FeatureStore with repo_path: {REPO_PATH}")
    # Initialize the store
    try:
        store = FeatureStore(repo_path=REPO_PATH)
        
        print("Applying definitions...")
        # In newer Feast versions, you can apply directly or it might pick up definitions from the repo_path
        # But usually 'apply' is a CLI command. In JS/Python API we might need to load them.
        # Actually, FeatureStore(repo_path=...) should load the definitions.
        
        # Let's try to materialize directly after defining them (they should be loaded from definitions.py)
        # Wait, apply is needed to update the registry.
        # If the CLI fails, we can use the internal apply logic if available.
        
        # For now, let's see if we can at least get the store object.
        print(f"Store project: {store.project}")
        
        # If apply is needed, the CLI is the standard way. 
        # But we can try to "materialize" if the registry exists.
        # Since 'apply' hasn't run, registry doesn't exist.
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    setup_with_api()

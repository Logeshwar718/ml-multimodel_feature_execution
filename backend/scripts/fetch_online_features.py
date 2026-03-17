from feast import FeatureStore
import pandas as pd
from pprint import pprint

REPO_PATH = "c:/Users/loges/OneDrive/Documents/Projects/dynamic-feature-execution-engine - Copy/backend/feature_store"

def fetch_sample_features(user_id: str):
    print(f"--- Fetching Online Features for: {user_id} ---")
    store = FeatureStore(repo_path=REPO_PATH)
    
    # 1. Define the features we want to pull
    feature_list = [
        "user_stats:age",
        "user_stats:browsing_time",
        "user_stats:purchase_count",
        "user_stats:purchase_history",
        "transformed_user_features:engagement_score",
        "transformed_user_features:customer_value"
    ]
    
    # 2. Query the Online Store
    try:
        response = store.get_online_features(
            features=feature_list,
            entity_rows=[{"user_id": user_id}]
        ).to_dict()
        
        # 3. Print results in a readable way
        print("\nResults:")
        for i, uid in enumerate(response["user_id"]):
            print(f"\nUser ID: {uid}")
            for feat in feature_list:
                # Feast returns feature names as 'view:feature' or just 'feature' depending on version/config
                # We'll check both
                feat_name = feat.split(":")[-1]
                val = response.get(feat_name, [None])[i]
                print(f"  - {feat_name:20}: {val}")
                
    except Exception as e:
        print(f"Error fetching features: {e}")

if __name__ == "__main__":
    
    fetch_sample_features(123)
    print("\n" + "="*40 + "\n")
    fetch_sample_features(456)

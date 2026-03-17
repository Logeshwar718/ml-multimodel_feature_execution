from feast import FeatureStore
import os

REPO_PATH = "c:/Users/loges/OneDrive/Documents/Projects/dynamic-feature-execution-engine - Copy/backend/feature_store"

def explore_feast():
    print(f"--- Feast Repository Explorer ---")
    print(f"Path: {REPO_PATH}\n")
    
    try:
        store = FeatureStore(repo_path=REPO_PATH)
        
        print("1. Entities:")
        for entity in store.list_entities():
            print(f"   - {entity.name}")
        
        print("\n2. Feature Views:")
        for fv in store.list_feature_views():
            print(f"   - {fv.name}:")
            for field in fv.schema:
                print(f"     * {field.name} ({field.dtype})")
        
        print("\n3. On-Demand Feature Views:")
        for odfv in store.list_on_demand_feature_views():
            print(f"   - {odfv.name}:")
            for field in odfv.schema:
                print(f"     * {field.name} ({field.dtype})")
                
    except Exception as e:
        print(f"Error connecting to Feast: {e}")

if __name__ == "__main__":
    explore_feast()

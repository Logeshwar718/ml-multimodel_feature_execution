import sys
import os
import json

# Add backend to path
sys.path.append("c:/Users/loges/OneDrive/Documents/Projects/dynamic-feature-execution-engine - Copy/backend")

from execution_engine.execution_engine import FeatureExecutionEngine

def verify_integration():
    print("Testing FeatureExecutionEngine with Feast integration...")
    engine = FeatureExecutionEngine()
    
    # Test user from populate_feast.py
    user_data = {"user_id": "user_123", "age": 28, "browsing_time": 15.5}
    models = ["purchase_model"]
    
    print(f"Executing models: {models} for {user_data}")
    result = engine.execute(models, user_data)
    
    print("\n--- Execution Metrics ---")
    print(f"Total Features: {result.metrics.total_features_executed}")
    print(f"From Feast: {result.metrics.features_from_feast}")
    print(f"From Cache: {result.metrics.features_from_cache}")
    print(f"Fresh Computed: {result.metrics.features_computed_fresh}")
    print(f"Total Time: {result.metrics.total_execution_time_ms}ms")
    
    print("\n--- Feature Results ---")
    for name, fr in result.feature_results.items():
        status = "Feast" if fr.from_feast else ("Cache" if fr.from_cache else "Computed")
        print(f"Feature: {name:25} | Value: {str(fr.value):10} | Source: {status}")

    if result.metrics.features_from_feast > 0:
        print("\nSUCCESS: Features successfully retrieved from Feast!")
    else:
        print("\nFAILURE: No features retrieved from Feast. Check online store population.")

if __name__ == "__main__":
    verify_integration()

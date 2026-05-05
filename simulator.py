import pipeline
from database import init_databases
from data_generator import setup_all_data
import time

def main():
    print("\n=== PipelineGuard Self-Healing Demo ===")
    
    print("\n[Step 0] Initializing databases and data...")
    init_databases()
    setup_all_data()
    
    print("\n[Step 1] Running pipeline on valid data (v1)...")
    pipeline.run_pipeline("data/orders_v1.json")
    
    time.sleep(2)
    print("\n[Step 2] Running pipeline on drifted data (v2 — renamed column, type mismatch, missing column)...")
    pipeline.run_pipeline("data/orders_v2.json")

    time.sleep(2)
    print("\n[Step 3] Running pipeline on heavily corrupted data (v3 — nulls, negatives, invalid enums)...")
    pipeline.run_pipeline("data/orders_v3.json")

    print("\n[END] Demo Complete. Check Streamlit Dashboard for results.")

if __name__ == "__main__":
    main()
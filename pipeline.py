import json
import os
from datetime import datetime
from database import get_connection
import schema_validator
import error_capture
import agent

EXPECTED_SCHEMA = {
    'order_id': str,
    'customer_id': str,
    'product_name': str,
    'quantity': int,
    'price': float,
    'order_date': str,
    'status': str,
    'region': str
}

def log_run(status, source_file, attempted, loaded, error_type=None, fix_applied=None, pr_url=None):
    conn = get_connection()
    conn.execute('''
        INSERT INTO pipeline_runs (started_at, completed_at, status, source_file, records_attempted, records_loaded, error_type, fix_applied, pr_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), status, source_file, attempted, loaded, error_type, fix_applied, pr_url))
    conn.commit()
    conn.close()

def run_pipeline(source_file):
    print(f"\n[>>>] Starting pipeline run for {source_file}")
    with open(source_file, 'r') as f:
        records = json.load(f)
        
    report = schema_validator.validate(records, EXPECTED_SCHEMA)
    
    if report["severity"] == "critical":
        print(f"[!] Validation failed with {len(report['issues'])} critical issues. Halting insertion.")
        # Fake an exception for capture
        error_obj = ValueError("Schema validation failed: Critical drift detected")
        context = error_capture.capture(error_obj, source_file, report, records, EXPECTED_SCHEMA)
        
        print("[*] Activating AI Agent for self-healing...")
        healing_result = agent.heal(context, records, EXPECTED_SCHEMA)
        
        if healing_result["success"]:
            print("[+] Healing successful! Proceeding with patched records.")
            records = healing_result["patched_records"]
            log_run("healed", source_file, len(records), len(records), "SchemaDrift", healing_result["fix_applied"], healing_result.get("pr_url"))
        else:
            print("[-] Healing failed. Pipeline halted.")
            log_run("failed", source_file, len(records), 0, "SchemaDrift")
            return False
    else:
        print("[+] Validation passed. No critical issues.")
        log_run("success", source_file, len(records), len(records))

    # Insert logic
    conn = get_connection()
    for r in records:
        conn.execute('INSERT OR IGNORE INTO orders (order_id, customer_id, product_name, quantity, price, order_date, status, region, ingested_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', (r.get('order_id'), r.get('customer_id'), r.get('product_name'), r.get('quantity'), r.get('price'), r.get('order_date'), r.get('status'), r.get('region'), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()
    print(f"[$] Inserted {len(records)} records into production.")
    return True
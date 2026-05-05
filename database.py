import sqlite3
import os

def get_connection(db_name="pipeline_prod.db"):
    return sqlite3.connect(db_name)

def init_databases():
    for db in ["pipeline_prod.db", "pipeline_staging.db"]:
        conn = get_connection(db)
        cursor = conn.cursor()
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE,
            customer_id TEXT,
            product_name TEXT,
            quantity INTEGER,
            price REAL,
            order_date TEXT,
            status TEXT,
            region TEXT,
            ingested_at TEXT
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            run_id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT,
            completed_at TEXT,
            status TEXT,
            source_file TEXT,
            records_attempted INTEGER,
            records_loaded INTEGER,
            error_type TEXT,
            fix_applied TEXT,
            pr_url TEXT
        )
        ''')
        
        conn.commit()
        conn.close()

if __name__ == "__main__":
    init_databases()
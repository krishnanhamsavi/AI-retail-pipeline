import traceback
import json
import os
from datetime import datetime

os.makedirs("errors", exist_ok=True)

def capture(exception, source_file, schema_report, raw_records, expected_schema):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    error_context = {
        "error_type": exception.__class__.__name__,
        "error_message": str(exception),
        "traceback": traceback.format_exc().splitlines()[-5:],
        "source_file": source_file,
        "schema_report": schema_report,
        "sample_records": raw_records[:3] if isinstance(raw_records, list) else [],
        "expected_schema": {k: v.__name__ for k, v in expected_schema.items()},
        "timestamp": timestamp,
        "previous_fixes": [] # To be populated by vector store
    }
    
    file_path = f"errors/error_{timestamp}.json"
    with open(file_path, "w") as f:
        json.dump(error_context, f, indent=2)
        
    print(f"[*] Error captured and saved to {file_path}")
    return error_context
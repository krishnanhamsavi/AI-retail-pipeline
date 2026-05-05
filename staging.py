import ast
import threading
import time
from schema_validator import validate

def run_with_timeout(func, args, timeout):
    result, exc = [], []
    def target():
        try: result.append(func(*args))
        except Exception as e: exc.append(e)
    
    thread = threading.Thread(target=target)
    thread.start()
    thread.join(timeout)
    
    if thread.is_alive(): return False, None, TimeoutError("Patch execution timed out after 10 seconds")
    if exc: return False, None, exc[0]
    return True, result[0], None

def test_patch(patch_code, original_records, expected_schema):
    start_time = time.time()
    
    # Safety check: No imports allowed
    tree = ast.parse(patch_code)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return {"success": False, "records_fixed": 0, "records_failed": len(original_records), "validation_errors": [{"issue": "Safety Violation: imports not allowed"}], "execution_time_ms": 0}

    local_scope = {}
    
    try:
        exec(patch_code, {"__builtins__": {
            "int": int, "float": float, "str": str, "dict": dict, "list": list,
            "len": len, "isinstance": isinstance, "type": type,
            "range": range, "enumerate": enumerate, "zip": zip,
            "map": map, "filter": filter,
            "any": any, "all": all, "max": max, "min": min,
            "sorted": sorted, "reversed": reversed,
            "abs": abs, "round": round,
            "bool": bool, "set": set, "tuple": tuple,
            "hasattr": hasattr, "getattr": getattr,
            "print": print,
            "Exception": Exception, "ValueError": ValueError, "TypeError": TypeError, "KeyError": KeyError,
            "None": None, "True": True, "False": False,
        }}, local_scope)
        if 'apply_fix' not in local_scope:
            raise ValueError("Function 'apply_fix' not found in patch code")
            
        apply_fix = local_scope['apply_fix']
        
        success, patched_records, err = run_with_timeout(apply_fix, (original_records,), 10.0)
        if not success: raise err
        
        validation = validate(patched_records, expected_schema)
        exec_time = int((time.time() - start_time) * 1000)
        
        if validation["severity"] == "critical":
            return {"success": False, "records_fixed": 0, "records_failed": len(original_records), "validation_errors": validation["issues"], "execution_time_ms": exec_time}
        return {"success": True, "records_fixed": len(patched_records), "records_failed": 0, "validation_errors": [], "execution_time_ms": exec_time, "patched_records": patched_records}
    except Exception as e:
        return {"success": False, "records_fixed": 0, "records_failed": len(original_records), "validation_errors": [{"issue": str(e)}], "execution_time_ms": int((time.time() - start_time) * 1000)}
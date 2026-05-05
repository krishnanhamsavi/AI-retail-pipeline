import difflib

def validate(records, expected_schema):
    issues = []
    critical = False
    allowed_statuses = {"pending", "shipped", "delivered", "cancelled"}
    
    if not records:
        return {"issues": issues, "severity": "warning", "can_auto_fix": False}

    sample = records[0] if isinstance(records, list) else records
    actual_columns = set(sample.keys())
    expected_columns = set(expected_schema.keys())
    
    for col, exp_type in expected_schema.items():
        if col not in actual_columns:
            # Check for rename
            renamed = None
            for act_col in actual_columns:
                if act_col not in expected_columns:
                    ratio = difflib.SequenceMatcher(None, col, act_col).ratio()
                    if ratio > 0.6:
                        renamed = act_col
                        break
            if renamed:
                issues.append({"issue_type": "RENAMED_COLUMN", "column": col, "expected": col, "actual": renamed, "affected_rows_count": len(records)})
                critical = True
            else:
                issues.append({"issue_type": "MISSING_COLUMN", "column": col, "expected": "Present", "actual": "Missing", "affected_rows_count": len(records)})
                critical = True

    for act_col in actual_columns:
        if act_col not in expected_columns:
            issues.append({"issue_type": "EXTRA_COLUMN", "column": act_col, "expected": "Not present", "actual": "Present", "affected_rows_count": len(records)})
            
    # Deep data check
    for record in records:
        for col, exp_type in expected_schema.items():
            val = record.get(col)
            
            if val is None and col in actual_columns:
                issues.append({"issue_type": "NULL_VALUE", "column": col, "expected": "Not Null", "actual": "Null", "affected_rows_count": 1})
                critical = True
                continue
                
            if val is not None:
                try:
                    exp_type(val)
                except ValueError:
                    issues.append({"issue_type": "TYPE_MISMATCH", "column": col, "expected": str(exp_type.__name__), "actual": str(type(val).__name__), "affected_rows_count": 1})
                    critical = True
                    
            if col == "status" and val is not None and val not in allowed_statuses:
                issues.append({"issue_type": "INVALID_VALUE", "column": col, "expected": "allowed statuses", "actual": val, "affected_rows_count": 1})
                critical = True

    # Deduplicate issues for cleaner reporting
    unique_issues = {tuple(i.items()): i for i in issues}.values()
    return {"issues": list(unique_issues), "severity": "critical" if critical else "warning", "can_auto_fix": critical}
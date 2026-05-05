import os
import json
import re
from anthropic import Anthropic
from dotenv import load_dotenv
import vector_store
import staging
import github_pr

load_dotenv()

def extract_json_block(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return None

def heal(error_context, raw_records, expected_schema):
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("[!] ANTHROPIC_API_KEY missing. Cannot invoke AI Agent.")
        return {"success": False, "message": "API key missing"}
        
    client = Anthropic(api_key=api_key)
    
    # Step 2: Search Vector Store
    past_fixes = vector_store.find_similar_fixes(error_context)
    past_fixes_text = ""
    if past_fixes:
        past_fixes_text = "Similar past fixes that worked:\n"
        for fix in past_fixes:
            if float(fix.get('success_rate', 0)) > 0.7:
                past_fixes_text += f"- Type: {fix.get('fix_type')}, Summary: {fix.get('patch_summary')}\nCode:\n{fix.get('patch_code')}\n"

    # Step 3: Loop / Retry
    max_retries = 3
    last_staging_error = ""
    
    for attempt in range(max_retries):
        print(f"[*] Agent generating patch (Attempt {attempt+1}/{max_retries})...")
        
        system_prompt = "You are an expert data engineer. Your job is to write Python patches that fix data pipeline failures. You write clean, minimal, correct Python code. You always return valid JSON using double quotes for keys."
        user_prompt = f"""A data pipeline has failed. Here is the full error context:
Error type: {error_context['error_type']}
Error message: {error_context['error_message']}

Expected schema:
{json.dumps(error_context['expected_schema'], indent=2)}

Actual data structure (first 3 records):
{json.dumps(error_context['sample_records'], indent=2)}

Schema issues detected:
{json.dumps(error_context['schema_report']['issues'], indent=2)}

{past_fixes_text}

{f"The last patch failed in staging with this error: {last_staging_error}" if last_staging_error else ""}

Write a Python patch function called `apply_fix(records)` that:
1. Accepts a list of raw records (list of dicts)
2. Fixes ALL the schema issues listed above
3. Returns a cleaned list of records matching the expected schema
4. Handles edge cases (null values, type conversion failures)
5. Never raises an exception, use try/except internally
6. DOES NOT contain ANY import statements.

Return ONLY valid JSON in this exact format:
{{
  "patch_code": "the complete Python function as a string",
  "fix_description": "one sentence describing what the patch does",
  "fix_type": "rename_column",
  "confidence": 0.95,
  "reasoning": "two sentences explaining why this fix works"
}}"""

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}]
        )
        
        ai_response = response.content[0].text
        parsed = extract_json_block(ai_response)
        
        if not parsed:
            last_staging_error = "Failed to parse JSON from your response. Return ONLY JSON."
            continue
            
        # Step 4: Staging
        print("[*] Testing patch in staging environment...")
        staging_res = staging.test_patch(parsed["patch_code"], raw_records, expected_schema)
        
        if staging_res["success"]:
            vector_store.store_fix(error_context, parsed["patch_code"], parsed["fix_description"], parsed["fix_type"])
            pr_url = github_pr.create_pr(parsed["patch_code"], parsed["fix_description"], error_context, staging_res)
            return {"success": True, "patched_records": staging_res["patched_records"], "pr_url": pr_url, "fix_applied": parsed["fix_description"]}
        else:
            last_staging_error = str(staging_res["validation_errors"])
            
    return {"success": False, "message": "Failed after max retries"}
from github import Github
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def create_pr(patch_code, fix_description, error_context, staging_results):
    token = os.getenv("GITHUB_TOKEN")
    repo_name = os.getenv("GITHUB_REPO")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    body = f"""## What failed
The pipeline failed with {error_context['error_type']} on {error_context['source_file']}

## What this patch does
{fix_description}

## Schema issues addressed
{str([i['issue_type'] + ' on ' + i['column'] for i in error_context['schema_report']['issues']])}

## Staging results
Tested on {staging_results['records_fixed']} records with {staging_results['records_failed']} failures

## Review checklist
- [ ] Patch logic reviewed
- [ ] Edge cases considered
- [ ] No sensitive data in patch
"""
    
    file_content = f"""# Auto-generated patch by PipelineGuard
# Error type: {error_context['error_type']}
# Generated at: {timestamp}
# Description: {fix_description}

{patch_code}
"""
    
    if not token or not repo_name:
        print("\n[!] GITHUB_TOKEN or GITHUB_REPO missing. Skipping PR creation.")
        print("--- PR BODY PREVIEW ---")
        print(body)
        print("-----------------------\n")
        return None
        
    try:
        g = Github(token)
        repo = g.get_repo(repo_name)
        branch_name = f"fix/auto-{timestamp}"
        
        sb = repo.get_branch(repo.default_branch)
        repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=sb.commit.sha)
        repo.create_file(f"patches/{timestamp}_fix.py", f"Auto-fix: {fix_description}", file_content, branch=branch_name)
        pr = repo.create_pull(title=f"[PipelineGuard] Auto-fix: {fix_description}", body=body, head=branch_name, base=repo.default_branch)
        return pr.html_url
    except Exception as e:
        print(f"[!] GitHub API Error: {e}")
        return None
import chromadb
from chromadb.utils import embedding_functions
import json
import hashlib
from datetime import datetime
import os

os.makedirs(".chromadb", exist_ok=True)

try:
    client = chromadb.PersistentClient(path="./.chromadb")
    embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    collection = client.get_or_create_collection(name="pipeline_fixes", embedding_function=embed_fn)
    VECTOR_STORE_ACTIVE = True
except Exception as e:
    print(f"[!] Warning: Vector store failed to initialize - {e}")
    VECTOR_STORE_ACTIVE = False

def _generate_id(error_type, cols):
    raw = f"{error_type}_{','.join(sorted(cols))}"
    return hashlib.md5(raw.encode()).hexdigest()

def store_fix(error_context, patch_code, fix_description, fix_type):
    if not VECTOR_STORE_ACTIVE: return
    
    cols = [issue["column"] for issue in error_context.get("schema_report", {}).get("issues", [])]
    fix_id = _generate_id(error_context["error_type"], cols)
    
    document = f"Error: {error_context['error_type']} - {error_context['error_message']}. Fix: {fix_description}"
    metadata = {
        "error_type": error_context["error_type"],
        "fix_type": fix_type,
        "success_rate": 1.0,
        "times_used": 1,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "patch_summary": fix_description,
        "patch_code": patch_code
    }
    
    collection.upsert(
        documents=[document],
        metadatas=[metadata],
        ids=[fix_id]
    )
    print(f"[*] Fix pattern stored in ChromaDB (ID: {fix_id})")

def find_similar_fixes(error_context, n_results=3):
    if not VECTOR_STORE_ACTIVE: return []
    
    query_doc = f"Error: {error_context['error_type']} - {error_context['error_message']}."
    results = collection.query(
        query_texts=[query_doc],
        n_results=n_results
    )
    
    if not results["metadatas"] or not results["metadatas"][0]:
        return []
        
    return results["metadatas"][0]

def get_all_fixes():
    if not VECTOR_STORE_ACTIVE: return []
    return collection.get()["metadatas"]
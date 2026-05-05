import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import os
import json
import subprocess
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="PipelineGuard Monitor", layout="wide")

def get_data(query):
    conn = sqlite3.connect('pipeline_prod.db')
    df = pd.read_sql(query, conn)
    conn.close()
    return df

st.sidebar.title("PipelineGuard")
st.sidebar.subheader("Autonomous Self-Healing Pipeline")

if st.sidebar.button("Run Demo Simulator"):
    with st.spinner("Running simulator... check terminal for live logs."):
        subprocess.run(["python", "simulator.py"])
    st.sidebar.success("Demo finished!")

st.sidebar.markdown("---")
st.sidebar.write("**Integrations Status:**")
st.sidebar.write("✅ GitHub Token Configured" if os.getenv("GITHUB_TOKEN") else "❌ GitHub Token Missing")
st.sidebar.write("✅ Anthropic API Key Configured" if os.getenv("ANTHROPIC_API_KEY") else "❌ Anthropic API Missing")

tab1, tab2, tab3 = st.tabs(["Pipeline Monitor", "Fix Library (Vector Store)", "Agent Activity"])

with tab1:
    st.header("Pipeline Monitor")
    try:
        runs_df = get_data("SELECT * FROM pipeline_runs ORDER BY run_id DESC")
        
        if not runs_df.empty:
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Runs", len(runs_df))
            col2.metric("Success Rate %", round(len(runs_df[runs_df['status'] == 'success']) / len(runs_df) * 100, 1) if len(runs_df)>0 else 0)
            col3.metric("Auto-Healed Count", len(runs_df[runs_df['status'] == 'healed']))
            col4.metric("Open PRs", runs_df['pr_url'].notna().sum())
            
            st.subheader("Run Timeline")
            fig = px.line(runs_df.sort_values('started_at'), x='started_at', y='records_loaded', color='status',
                          color_discrete_map={"success": "teal", "failed": "coral", "healed": "#FFA500"})
            st.plotly_chart(fig, use_container_width=True)
            
            st.subheader("Recent Runs")
            st.dataframe(runs_df[['started_at', 'source_file', 'status', 'records_loaded', 'error_type', 'fix_applied', 'pr_url']], use_container_width=True)
        else:
            st.info("No runs yet. Run the demo to generate data.")
    except sqlite3.OperationalError:
        st.info("Database not initialized. Run simulator first.")

with tab2:
    st.header("Fix Library (ChromaDB Vector Store)")
    import vector_store
    fixes = vector_store.get_all_fixes()
    if fixes:
        fix_df = pd.DataFrame(fixes)
        st.dataframe(fix_df[['error_type', 'fix_type', 'success_rate', 'times_used', 'created_at', 'patch_summary']])
        
        st.subheader("Inspect Patch")
        selected_idx = st.selectbox("Select a patch to view code:", range(len(fixes)), format_func=lambda x: fixes[x]['patch_summary'])
        st.code(fixes[selected_idx]['patch_code'], language='python')
    else:
        st.info("No fixes stored in ChromaDB yet.")
        
with tab3:
    st.header("Agent Error Log")
    if os.path.exists("errors"):
        files = sorted(os.listdir("errors"), reverse=True)
        if files:
            for file in files:
                with open(os.path.join("errors", file), 'r') as f:
                    try:
                        data = json.load(f)
                        with st.expander(f"{data.get('timestamp')} - {data.get('error_type')} - {data.get('source_file')}"):
                            st.write(f"**Message:** {data.get('error_message')}")
                            st.json(data.get('schema_report'))
                    except json.JSONDecodeError:
                        pass
        else:
            st.info("No errors captured.")
    else:
        st.info("Error directory does not exist yet.")
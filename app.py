import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import json
import subprocess
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="PipelineGuard",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* ── Global ── */
    html, body, [class*="css"] { font-family: 'Inter', 'Segoe UI', sans-serif; }

    /* ── Metric cards ── */
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 24px 20px 20px;
        text-align: left;
        box-shadow: 0 2px 8px rgba(0,0,0,0.07);
        position: relative;
        overflow: hidden;
    }
    .kpi-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 4px;
        border-radius: 14px 14px 0 0;
    }
    .kpi-blue::before   { background: #2563eb; }
    .kpi-green::before  { background: #059669; }
    .kpi-amber::before  { background: #d97706; }
    .kpi-purple::before { background: #7c3aed; }
    .kpi-value {
        font-size: 2.6rem;
        font-weight: 800;
        line-height: 1.1;
        margin: 8px 0 4px;
    }
    .kpi-label {
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        color: #475569;
    }
    .kpi-blue   .kpi-value { color: #2563eb; }
    .kpi-green  .kpi-value { color: #059669; }
    .kpi-amber  .kpi-value { color: #d97706; }
    .kpi-purple .kpi-value { color: #7c3aed; }

    /* ── Hero ── */
    .hero {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 100%);
        border-radius: 14px;
        padding: 32px 40px;
        color: #f1f5f9;
        margin-bottom: 28px;
        border: 1px solid #1e3a5f;
    }
    .hero h1 { margin: 0 0 8px; font-size: 1.85rem; font-weight: 800; color: #f8fafc; }
    .hero p  { margin: 0; font-size: 0.97rem; line-height: 1.7; color: #cbd5e1; }

    /* ── Sidebar workflow steps ── */
    .wf-step {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 9px 10px;
        border-radius: 8px;
        margin: 4px 0;
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.06);
    }
    .wf-num {
        min-width: 22px;
        height: 22px;
        background: #2563eb;
        color: white;
        border-radius: 50%;
        font-size: 11px;
        font-weight: 700;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-top: 1px;
    }
    .wf-title { font-weight: 600; font-size: 12.5px; color: #e2e8f0; }
    .wf-desc  { font-size: 11px; color: #94a3b8; margin-top: 2px; }

    /* ── Fix Library card ── */
    .fix-header {
        border-left: 4px solid #2563eb;
        padding: 12px 14px;
        background: #f8faff;
        border-radius: 0 8px 8px 0;
        margin-bottom: 12px;
    }
    .fix-summary { font-size: 13.5px; color: #0f172a; margin-top: 8px; line-height: 1.55; }

    /* ── Issue rows ── */
    .issue-row {
        padding: 7px 12px;
        border-radius: 6px;
        margin: 4px 0;
        font-size: 12.5px;
        border-left: 3px solid #e2e8f0;
        background: #f8fafc;
        color: #1e293b;
    }
    .issue-RENAMED { border-left-color: #f59e0b; background: #fffbeb; }
    .issue-MISSING { border-left-color: #ef4444; background: #fef2f2; }
    .issue-TYPE    { border-left-color: #8b5cf6; background: #faf5ff; }
    .issue-NULL    { border-left-color: #3b82f6; background: #eff6ff; }
    .issue-INVALID { border-left-color: #ec4899; background: #fdf2f8; }
    .issue-EXTRA   { border-left-color: #14b8a6; background: #f0fdfa; }

    /* ── Status pills ── */
    .pill {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .pill-success { background: #dcfce7; color: #166534; }
    .pill-healed  { background: #fef9c3; color: #854d0e; }
    .pill-failed  { background: #fee2e2; color: #991b1b; }

    /* ── Misc ── */
    .section-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 4px;
    }
    .section-sub {
        font-size: 0.85rem;
        color: #1e293b;
        margin-bottom: 18px;
        line-height: 1.55;
    }

    div[data-testid="stTabs"] button {
        font-weight: 600;
        font-size: 13.5px;
    }
</style>
""", unsafe_allow_html=True)


def get_data(query):
    try:
        conn = sqlite3.connect('pipeline_prod.db')
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception:
        return pd.DataFrame()


PLOTLY_LAYOUT = dict(
    plot_bgcolor='rgba(0,0,0,0)',
    paper_bgcolor='rgba(0,0,0,0)',
    font=dict(family='Inter, Segoe UI, sans-serif', color='#374151', size=12),
    margin=dict(l=0, r=0, t=10, b=0),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                bgcolor='rgba(0,0,0,0)'),
)


# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## PipelineGuard")
    st.caption("Autonomous Self-Healing Data Pipeline")
    st.divider()

    if st.button("Run Demo Simulator", use_container_width=True, type="primary"):
        with st.spinner("Running all 3 pipeline scenarios..."):
            subprocess.run(["python", "simulator.py"])
        st.success("Complete. Refresh the dashboard.")

    st.divider()
    st.markdown("**Integration Status**")
    gh = bool(os.getenv("GITHUB_TOKEN"))
    ai = bool(os.getenv("ANTHROPIC_API_KEY"))
    for ok, label in [(gh, "GitHub Token"), (ai, "Anthropic API Key")]:
        dot   = "#22c55e" if ok else "#ef4444"
        state = "Connected" if ok else "Missing"
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:8px;padding:6px 0;">'
            f'<div style="width:9px;height:9px;border-radius:50%;background:{dot};flex-shrink:0;"></div>'
            f'<span style="font-size:13px;color:#e2e8f0;font-weight:500;">{label}</span>'
            f'<span style="font-size:11px;color:{dot};margin-left:auto;font-weight:600;">{state}</span>'
            f'</div>',
            unsafe_allow_html=True
        )

    st.divider()
    st.markdown("**Self-Healing Workflow**")

    steps = [
        ("Ingest",   "Reads JSON records from the source file"),
        ("Detect",   "Flags renamed columns, type errors, and nulls"),
        ("Recall",   "Queries ChromaDB for similar past fixes"),
        ("Generate", "Claude writes a Python patch function"),
        ("Sandbox",  "AST-safe exec with a 10-second timeout"),
        ("PR",       "Commits the patch and opens a GitHub Pull Request"),
    ]
    for n, (title, desc) in enumerate(steps, 1):
        st.markdown(f"""
        <div style="display:flex;align-items:flex-start;gap:10px;padding:10px 11px;
                    border-radius:8px;margin:4px 0;
                    background:rgba(255,255,255,0.05);
                    border:1px solid rgba(255,255,255,0.08);">
            <div style="min-width:24px;height:24px;background:#3b82f6;color:#ffffff;
                        border-radius:50%;font-size:11px;font-weight:800;
                        display:flex;align-items:center;justify-content:center;
                        flex-shrink:0;margin-top:1px;">{n}</div>
            <div>
                <div style="font-weight:700;font-size:13px;color:#ffffff !important;
                            letter-spacing:0.2px;">{title}</div>
                <div style="font-size:11.5px;color:#cbd5e1 !important;margin-top:2px;
                            line-height:1.4;">{desc}</div>
            </div>
        </div>""", unsafe_allow_html=True)


# ── HERO ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>PipelineGuard — Live Monitor</h1>
  <p>
    When incoming data drifts from the expected schema, PipelineGuard halts the pipeline,
    asks Claude to write a targeted fix, tests it in an isolated sandbox, ingests the cleaned
    records, and opens a GitHub Pull Request — all without human intervention.
  </p>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs([
    "Pipeline Monitor",
    "Fix Library (Vector Store)",
    "Agent Activity Log",
])


# ── TAB 1 — PIPELINE MONITOR ──────────────────────────────────────────────────
with tab1:
    runs_df = get_data("SELECT * FROM pipeline_runs ORDER BY run_id DESC")

    if runs_df.empty:
        st.info("No pipeline runs yet. Click Run Demo Simulator in the sidebar.")
    else:
        total         = len(runs_df)
        success_count = len(runs_df[runs_df['status'] == 'success'])
        healed_count  = len(runs_df[runs_df['status'] == 'healed'])
        failed_count  = len(runs_df[runs_df['status'] == 'failed'])
        effective_pct = round((success_count + healed_count) / total * 100, 1)
        open_prs      = int(runs_df['pr_url'].notna().sum())

        c1, c2, c3, c4 = st.columns(4)
        for col, cls, label, val in [
            (c1, "kpi-blue",   "Total Runs",            total),
            (c2, "kpi-green",  "Effective Success Rate", f"{effective_pct}%"),
            (c3, "kpi-amber",  "Auto-Healed Runs",       healed_count),
            (c4, "kpi-purple", "Open PRs",               open_prs),
        ]:
            col.markdown(
                f'<div class="kpi-card {cls}">'
                f'<div class="kpi-label">{label}</div>'
                f'<div class="kpi-value">{val}</div>'
                f'</div>', unsafe_allow_html=True
            )

        st.markdown("<br>", unsafe_allow_html=True)

        col_line, col_pie = st.columns([3, 2])

        with col_line:
            st.markdown('<div class="section-title">Records Loaded Over Time</div>', unsafe_allow_html=True)
            fig = px.line(
                runs_df.sort_values('started_at'),
                x='started_at', y='records_loaded', color='status',
                markers=True,
                color_discrete_map={
                    "success": "#059669",
                    "healed":  "#d97706",
                    "failed":  "#ef4444",
                },
                labels={"started_at": "Run Time", "records_loaded": "Records Loaded", "status": "Outcome"},
            )
            fig.update_layout(**PLOTLY_LAYOUT)
            fig.update_xaxes(showgrid=False, linecolor='#e2e8f0')
            fig.update_yaxes(showgrid=True, gridcolor='#f1f5f9', linecolor='#e2e8f0')
            st.plotly_chart(fig, use_container_width=True)

        with col_pie:
            st.markdown('<div class="section-title">Outcome Breakdown</div>', unsafe_allow_html=True)
            pie = go.Figure(go.Pie(
                labels=["Clean Pass", "Auto-Healed", "Failed"],
                values=[success_count, healed_count, failed_count],
                hole=0.55,
                marker_colors=["#059669", "#d97706", "#ef4444"],
                textinfo='percent+label',
                textfont=dict(size=12),
            ))
            pie.update_layout(
                **{**PLOTLY_LAYOUT, "margin": dict(l=0, r=0, t=10, b=40)},
                showlegend=False,
            )
            st.plotly_chart(pie, use_container_width=True)

        st.markdown('<div class="section-title">Recent Pipeline Runs</div>', unsafe_allow_html=True)
        display = runs_df[[
            'started_at', 'source_file', 'status',
            'records_loaded', 'error_type', 'fix_applied', 'pr_url'
        ]].copy()
        display['source_file'] = display['source_file'].str.replace('data/', '', regex=False)
        display.columns = [
            'Started At', 'Source File', 'Status',
            'Records Loaded', 'Error Type', 'Fix Applied', 'PR URL'
        ]
        st.dataframe(
            display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "PR URL": st.column_config.LinkColumn("PR URL", display_text="View PR"),
                "Records Loaded": st.column_config.NumberColumn(format="%d"),
                "Fix Applied": st.column_config.TextColumn(width="large"),
            }
        )


# ── TAB 2 — FIX LIBRARY ───────────────────────────────────────────────────────
with tab2:
    st.markdown('<div class="section-title">ChromaDB Fix Library</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-sub">'
        'Every successful AI-generated patch is embedded as a vector and stored here. '
        'The next time a similar schema failure occurs, PipelineGuard retrieves the best match '
        'as a few-shot example before calling Claude, making future fixes faster and cheaper.'
        '</div>',
        unsafe_allow_html=True
    )

    import vector_store
    fixes = vector_store.get_all_fixes()

    if not fixes:
        st.info("No fixes stored yet. Run the simulator to generate healing events.")
    else:
        st.metric("Fixes in Memory", len(fixes))
        st.divider()

        for i, fix in enumerate(fixes):
            fix_type  = fix.get('fix_type', 'unknown').replace('_', ' ').title()
            created   = fix.get('created_at', '')[:16]
            label     = f"Fix {i+1}  —  {fix_type}  —  {created}"

            with st.expander(label, expanded=(i == 0)):
                m1, m2, m3 = st.columns(3)
                m1.metric("Error Type",   fix.get('error_type', '—'))
                m2.metric("Success Rate", f"{float(fix.get('success_rate', 1)) * 100:.0f}%")
                m3.metric("Times Used",   fix.get('times_used', 1))

                st.markdown(
                    f'<div class="fix-header">'
                    f'<strong>What it does</strong>'
                    f'<div class="fix-summary">{fix.get("patch_summary", "—")}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
                st.code(fix.get('patch_code', ''), language='python')


# ── TAB 3 — AGENT ACTIVITY LOG ───────────────────────────────────────────────
with tab3:
    st.markdown('<div class="section-title">Agent Error Log</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-sub">'
        'Every schema failure is captured as a structured JSON snapshot — '
        'the exact error, every issue the validator flagged, and the raw records that triggered healing.'
        '</div>',
        unsafe_allow_html=True
    )

    ISSUE_META = {
        "RENAMED_COLUMN": ("Renamed Column",  "issue-RENAMED"),
        "MISSING_COLUMN": ("Missing Column",  "issue-MISSING"),
        "TYPE_MISMATCH":  ("Type Mismatch",   "issue-TYPE"),
        "NULL_VALUE":     ("Null Value",       "issue-NULL"),
        "INVALID_VALUE":  ("Invalid Value",    "issue-INVALID"),
        "EXTRA_COLUMN":   ("Extra Column",     "issue-EXTRA"),
    }

    if not os.path.exists("errors") or not os.listdir("errors"):
        st.info("No errors captured yet.")
    else:
        files = sorted(os.listdir("errors"), reverse=True)
        st.metric("Total Errors Captured", len(files))
        st.divider()

        for file in files:
            try:
                with open(os.path.join("errors", file), 'r') as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue

            ts     = data.get('timestamp', file)[:16]
            src    = data.get('source_file', '—').replace('data/', '')
            msg    = data.get('error_message', '—')
            issues = data.get('schema_report', {}).get('issues', [])

            with st.expander(f"{ts}  —  Schema Drift  —  {src}"):
                st.markdown(f"**Error:** `{msg}`")

                if issues:
                    st.markdown("**Issues detected:**")
                    for iss in issues:
                        itype  = iss.get('issue_type', '?')
                        col    = iss.get('column', '?')
                        exp    = iss.get('expected', '?')
                        actual = iss.get('actual', '?')
                        rows   = iss.get('affected_rows_count', '?')
                        label, css = ISSUE_META.get(itype, (itype, ""))
                        st.markdown(
                            f'<div class="issue-row {css}">'
                            f'<strong>{label}</strong> on <code>{col}</code> — '
                            f'expected <code>{exp}</code>, got <code>{actual}</code> '
                            f'<span style="color:#94a3b8;font-size:11px">({rows} row{"s" if rows != 1 else ""})</span>'
                            f'</div>',
                            unsafe_allow_html=True
                        )

                with st.expander("View raw sample records"):
                    st.json(data.get('sample_records', []))

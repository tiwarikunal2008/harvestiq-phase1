import json
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="HarvestIQ Dashboard", layout="wide")
st.title("HarvestIQ — Saurashtra Cotton Procurement Dashboard")
st.caption("Phase 1 · BRD Measures (R12–R17) & 12-Month Run Logs")

section = st.sidebar.radio(
    "Select Section",
    [
        "Overview & Rajkot Gap",
        "Moisture & Reconciliation",
        "APMC & Payment Summary",
        "12-Month Run Logs",
    ],
)

sql_path = Path("sql/client_measures.sql")
log_dir = Path("reports/run_logs")

if section == "Overview & Rajkot Gap":
    st.subheader("Overview & Rajkot APMC Price Gap")
    c1, c2, c3 = st.columns(3)
    c1.metric("Benchmark Basis", "8% / 12% Check")
    c2.metric("Unit Standard", "20 kg / Maund")
    c3.metric("SQL Measures File", "Present" if sql_path.exists() else "Missing")
    st.info("Connect clean DuckDB/Parquet output here for daily purchase vs. Rajkot APMC comparison.")

elif section == "Moisture & Reconciliation":
    st.subheader("Moisture Adjustment & Row-Status Reconciliation")
    st.write("Verify Loaded, Corrected, and Excluded row counts with zero reconciliation mismatch.")
    if sql_path.exists():
        with st.expander("View sql/client_measures.sql"):
            st.code(sql_path.read_text(encoding="utf-8"), language="sql")

elif section == "APMC & Payment Summary":
    st.subheader("Weekly Summaries, Payment Delays & Volume")
    st.info("Display Gondal Yard (Gondal APMC) vs. Gate Purchases (Rajkot APMC) and weekly village volumes.")

else:
    st.subheader("12-Month Run Logs")
    files = sorted(log_dir.glob("*.json")) if log_dir.exists() else []
    if not files:
        st.warning("No logs found in reports/run_logs/. Add all_months_run_log.json or month_01.json to month_12.json.")
    else:
        rows = []
        loaded_logs = []
        for f in files:
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                st.error(f"Invalid JSON in {f.name}: {exc}")
                continue
            loaded_logs.append((f.name, data))
            if isinstance(data, list):
                rows.extend([item for item in data if isinstance(item, dict)])
            elif isinstance(data, dict):
                rows.append(data)

        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("Run log JSON files found, but no structured records to display.")

        for name, data in loaded_logs:
            with st.expander(name):
                st.json(data)

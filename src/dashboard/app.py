
import sys
import os
os.environ["NLTK_DISABLE_IMPORT_SECURITY"] = "1"

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, project_root)


import streamlit as st
import pandas as pd
from src.result_store.db import init_db, get_all_scans, clear_scan_history
from src.pipeline import run_pipeline


init_db()
st.title("🛡️ Phishing Detection Dashboard")

# --- Upload and analyze ---
uploaded = st.file_uploader("Upload a .eml or .txt file", type=["eml", "txt"])
if uploaded:
    raw_bytes = uploaded.read()
    result = run_pipeline(raw_bytes)

    if "error" in result:
        st.error(result["error"])
    else:
        icon = "🚨" if result["risk_tier"] in ("High", "Critical") else "✅"
        badge = " (previously scanned)" if result.get("duplicate") else ""
        st.markdown(f"### {icon} {result['risk_tier']} risk ({result['probability']*100:.0f}%){badge}")
        st.write(f"**Sender:** {result['sender']}")
        st.write(f"**Subject:** {result['subject']}")

# --- Summary metrics ---
scans = get_all_scans()
if scans:
    df = pd.DataFrame(scans)
    total = len(df)
    flagged = len(df[df["risk_tier"].isin(["High", "Critical"])])

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Scanned", total)
    c2.metric("Flagged High/Critical", flagged)
    c3.metric("Avg Risk Score", f"{df['probability'].mean()*100:.0f}%")

    st.subheader("Risk Distribution")
    st.bar_chart(df["risk_tier"].value_counts())

    st.subheader("Scan History")
    st.dataframe(df[["sender", "subject", "probability", "risk_tier"]])

    if st.button("🗑️ Clear History"):
        clear_scan_history()
        st.rerun()
else:
    st.caption("No scans yet — upload an email to get started.")

'''PUBLIC INTERFACE (called from app.py):
    render_dashboard_tab() -> None

Depends on:
    modules.module6_risk_scoring.FEATURE_IMPORTANCE
    modules.module8_result_store.load_feedback_stats, clear_scan_history,
        build_executive_report_csv'''


from collections import Counter
import streamlit as st
import plotly.graph_objects as go

from modules import module6_risk_scoring as risk_engine
from modules import module8_result_store as result_store


def _render_summary_metrics() -> None:
    total = len(st.session_state.scans)
    phishing_count = sum(1 for s in st.session_state.scans if s["risk_tier"] in ("High", "Critical"))
    avg_risk = (sum(s["probability"] for s in st.session_state.scans) / total * 100) if total else 0
    detect_rate = (phishing_count / total * 100) if total else 0
    feedback_stats = result_store.load_feedback_stats()
    confirmed_n = feedback_stats.get("confirmed", 0)
    disputed_n = feedback_stats.get("disputed", 0)
    agreement = (confirmed_n / (confirmed_n + disputed_n) * 100) if (confirmed_n + disputed_n) else None

    m1, m2, m3, m4 = st.columns(4)
    for col, label, value, sub in [
        (m1, "Total Scanned", f"{total}", "this session"),
        (m2, "Phishing Detected", f"{phishing_count}", f"{detect_rate:.1f}% detection rate"),
        (m3, "Avg Risk Score", f"{avg_risk:.0f}%", "across all emails"),
        (m4, "Analyst Agreement", f"{agreement:.0f}%" if agreement is not None else "n/a",
         f"{confirmed_n} confirmed / {disputed_n} disputed"),
    ]:
        col.markdown(
            f'<div class="metric-box"><div class="metric-label">{label}</div>'
            f'<div class="metric-value">{value}</div><div class="metric-sub">{sub}</div></div>',
            unsafe_allow_html=True
        )


def _render_risk_distribution() -> None:
    st.markdown("**Risk Distribution**")
    buckets = ["0-20%", "21-40%", "41-60%", "61-80%", "81-100%"]
    counts = [0, 0, 0, 0, 0]
    for s in st.session_state.scans:
        p = s["probability"] * 100
        idx = min(int(p // 20), 4)
        counts[idx] += 1
    colors = ["#3b6df0", "#3ddc84", "#ffb84d", "#ff8a4d", "#ff5c5c"]
    fig_dist = go.Figure(go.Bar(x=buckets, y=counts, marker_color=colors))
    fig_dist.update_layout(height=220, margin=dict(t=10, b=10, l=10, r=10),
                            paper_bgcolor="#161a23", plot_bgcolor="#161a23",
                            font_color="#e6e8ee")
    st.plotly_chart(fig_dist, use_container_width=True)


def _render_top_keywords() -> None:
    st.markdown("**Top Phishing Keywords**")
    keyword_counter: Counter = st.session_state.keyword_counter
    top_kw = keyword_counter.most_common(8)
    if top_kw:
        words, freqs = zip(*top_kw)
        fig_kw = go.Figure(go.Bar(x=freqs, y=words, orientation="h", marker_color="#3b6df0"))
    else:
        fig_kw = go.Figure(go.Bar(x=[0], y=["(none yet)"], orientation="h", marker_color="#3b6df0"))
    fig_kw.update_layout(height=240, margin=dict(t=10, b=10, l=10, r=10),
                          paper_bgcolor="#161a23", plot_bgcolor="#161a23",
                          font_color="#e6e8ee", yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig_kw, use_container_width=True)


def _render_risk_trend() -> None:
    st.markdown("**Risk Trend Over Time**")
    st.caption("Historical trend queried from the Result Store — persists across app restarts.")
    if not st.session_state.scans:
        st.caption("No historical data yet — analyze an email to start the trend.")
        return
    ordered = list(reversed(st.session_state.scans))
    x_vals = [s["scanned_at"] if s.get("scanned_at") else s["timestamp"] for s in ordered]
    y_vals = [s["probability"] * 100 for s in ordered]
    tier_colors = {"Low": "#3ddc84", "Medium": "#ffb84d", "High": "#ff8a4d", "Critical": "#ff5c5c"}
    marker_colors = [tier_colors.get(s["risk_tier"], "#3b6df0") for s in ordered]
    fig_trend = go.Figure(go.Scatter(
        x=x_vals, y=y_vals, mode="lines+markers",
        line=dict(color="#3b6df0", width=2),
        marker=dict(color=marker_colors, size=8, line=dict(width=1, color="#161a23")),
    ))
    fig_trend.add_hline(y=60, line_dash="dot", line_color="#ff8a4d", opacity=0.6)
    fig_trend.update_layout(height=220, margin=dict(t=10, b=10, l=10, r=10),
                             paper_bgcolor="#161a23", plot_bgcolor="#161a23",
                             font_color="#e6e8ee", yaxis=dict(range=[0, 100], title="Risk %"),
                             xaxis=dict(title=None, showticklabels=len(ordered) <= 20))
    st.plotly_chart(fig_trend, use_container_width=True)


def _render_export_controls() -> None:
    st.markdown("**Executive Report Export**")
    ec1, ec2 = st.columns(2)
    with ec1:
        csv_report = result_store.build_executive_report_csv(st.session_state.scans)
        st.download_button(
            "📄 Export Full History (CSV)", csv_report,
            file_name="phishguard_executive_report.csv", mime="text/csv",
            use_container_width=True, disabled=not st.session_state.scans,
        )
    with ec2:
        if st.button("🗑️ Reset Result Store", use_container_width=True, disabled=not st.session_state.scans):
            result_store.clear_scan_history()
            st.session_state.scans = []
            st.session_state.keyword_counter = Counter()
            st.session_state.last_result = None
            st.rerun()


def _render_feature_importance() -> None:
    with st.container(border=True):
        st.markdown('<div class="card-title">🕸️ ML Feature Importance</div>', unsafe_allow_html=True)
        cats = list(risk_engine.FEATURE_IMPORTANCE.keys())
        vals = list(risk_engine.FEATURE_IMPORTANCE.values())
        fig_radar = go.Figure(go.Scatterpolar(r=vals + [vals[0]], theta=cats + [cats[0]],
                                               fill="toself", line_color="#3b6df0"))
        fig_radar.update_layout(
            polar=dict(bgcolor="#161a23", radialaxis=dict(visible=True, range=[0, 100], color="#7d8695"),
                       angularaxis=dict(color="#e6e8ee")),
            height=320, margin=dict(t=20, b=20, l=40, r=40),
            paper_bgcolor="#161a23", font_color="#e6e8ee", showlegend=False
        )
        st.plotly_chart(fig_radar, use_container_width=True)
        st.caption("Feature weights are illustrative of the model's relative signal strength, not live gradients.")


def render_dashboard_tab() -> None:
    """Entry point called from app.py inside `with tab2:`."""
    with st.container(border=True):
        st.markdown('<div class="card-title">📊 Detection Dashboard</div>', unsafe_allow_html=True)
        _render_summary_metrics()
        _render_risk_distribution()
        _render_top_keywords()
        _render_risk_trend()
        _render_export_controls()

    _render_feature_importance()

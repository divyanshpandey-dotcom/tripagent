import streamlit as st
from models.schemas import DemandSignal


SEVERITY_ICONS = {
    "high": "🔴",
    "medium": "🟡",
    "low": "🟢",
}


def render_alerts(signals: list[DemandSignal]):
    """Render demand signal alerts in Streamlit."""
    if not signals:
        st.info("No significant demand signals found.")
        return

    for signal in signals:
        icon = SEVERITY_ICONS.get(signal.severity, "⚪")
        severity_color = {"high": "red", "medium": "orange", "low": "green"}.get(signal.severity, "gray")

        st.markdown(
            f"""<div style="padding: 10px; margin: 5px 0; border-left: 4px solid {severity_color}; background: #f8f9fa; border-radius: 4px;">
            <strong>{icon} {signal.event}</strong> — {signal.date}<br/>
            <span style="color: #555;">{signal.impact}</span>
            </div>""",
            unsafe_allow_html=True,
        )

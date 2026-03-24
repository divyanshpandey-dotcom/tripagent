import streamlit as st
from models.schemas import BookingRecommendation


CONFIDENCE_ICONS = {
    "high": "✅",
    "medium": "⚠️",
    "low": "❓",
}


def render_recommendations(recommendations: list[BookingRecommendation]):
    """Render booking recommendations in Streamlit."""
    for rec in recommendations:
        icon = CONFIDENCE_ICONS.get(rec.confidence, "")
        st.markdown(
            f"""<div style="padding: 12px; margin: 8px 0; background: #f0f7ff; border-radius: 8px; border: 1px solid #d0e3ff;">
            <h4 style="margin: 0;">{icon} {rec.category.upper()}</h4>
            <p style="font-size: 18px; margin: 8px 0; font-weight: 600;">{rec.action}</p>
            <p style="color: #555; margin: 0;">{rec.reason}</p>
            <span style="font-size: 12px; color: #888;">Confidence: {rec.confidence}</span>
            </div>""",
            unsafe_allow_html=True,
        )

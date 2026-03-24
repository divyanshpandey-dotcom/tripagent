import streamlit as st
from models.schemas import BookingLink


LABEL_STYLES = {
    "cheapest": {"bg": "#d4edda", "border": "#28a745", "badge": "CHEAPEST"},
    "best value": {"bg": "#cce5ff", "border": "#007bff", "badge": "BEST VALUE"},
    "flexible": {"bg": "#fff3cd", "border": "#ffc107", "badge": "FLEXIBLE"},
    "compare": {"bg": "#f8f9fa", "border": "#6c757d", "badge": "COMPARE"},
}


def render_booking_links(links: list[BookingLink]):
    """Render clickable booking links in Streamlit."""
    if not links:
        return

    for link in links:
        style = LABEL_STYLES.get(link.label, LABEL_STYLES["compare"])
        st.markdown(
            f"""<a href="{link.url}" target="_blank" style="text-decoration: none;">
            <div style="padding: 12px 16px; margin: 6px 0; background: {style['bg']};
                        border-left: 4px solid {style['border']}; border-radius: 6px;
                        display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <strong style="color: #333; font-size: 16px;">{link.platform}</strong>
                    <span style="background: {style['border']}; color: white; padding: 2px 8px;
                                 border-radius: 10px; font-size: 11px; margin-left: 8px;">{style['badge']}</span>
                    <br/><span style="color: #555; font-size: 14px;">{link.price}</span>
                </div>
                <span style="color: {style['border']}; font-size: 20px;">→</span>
            </div></a>""",
            unsafe_allow_html=True,
        )

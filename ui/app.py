import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from agents.orchestrator import parse_query, run
from ui.components.heatmap import render_price_heatmap
from ui.components.alerts import render_alerts
from ui.components.recommendation import render_recommendations
from ui.components.booking_links import render_booking_links

st.set_page_config(page_title="TripAgent — Best Time to Book", page_icon="✈️", layout="wide")

st.markdown("""
<h1 style="text-align: center;">✈️ TripAgent</h1>
<h3 style="text-align: center; color: #666; font-weight: normal;">Best Time to Book Predictor</h3>
<p style="text-align: center; color: #888;">Powered by multi-agent AI with live web search</p>
""", unsafe_allow_html=True)

st.divider()

# Input form
col1, col2, col3 = st.columns(3)
with col1:
    origin = st.text_input("From", value="Hyderabad", placeholder="Departure city")
with col2:
    destination = st.text_input("To", value="Bali", placeholder="Destination")
with col3:
    month_options = ["January", "February", "March", "April", "May", "June",
                     "July", "August", "September", "October", "November", "December"]
    travel_month = st.selectbox("Travel Month", month_options, index=3)

col4, col5 = st.columns(2)
with col4:
    travel_year = st.number_input("Year", min_value=2025, max_value=2027, value=2026)
with col5:
    st.write("")
    st.write("")
    analyze = st.button("🔍 Analyze Best Time to Book", type="primary", use_container_width=True)

if analyze:
    if not origin or not destination:
        st.error("Please enter both origin and destination.")
        st.stop()

    query_text = f"Best time to book flights from {origin} to {destination} in {travel_month} {travel_year}"

    with st.status("🔍 Researching...", expanded=True) as status:
        st.write("Parsing your query...")
        query = parse_query(query_text)
        st.write(f"Route: **{query.origin} → {query.destination}** | {query.travel_month} {query.travel_year}")

        st.write("🔎 Running 3 research agents in parallel...")
        st.write("&nbsp;&nbsp;&nbsp;&nbsp;📊 Price Scanner — searching flight & hotel prices", unsafe_allow_html=True)
        st.write("&nbsp;&nbsp;&nbsp;&nbsp;📅 Demand Signal — checking festivals, holidays, seasons", unsafe_allow_html=True)
        st.write("&nbsp;&nbsp;&nbsp;&nbsp;⏰ Booking Window — analyzing advance booking patterns", unsafe_allow_html=True)

        result = run(query)
        status.update(label="✅ Analysis complete!", state="complete", expanded=False)

    # Store result in session state
    st.session_state["result"] = result
    st.session_state["travel_month"] = travel_month
    st.session_state["travel_year"] = travel_year

# Display results
if "result" in st.session_state:
    result = st.session_state["result"]
    travel_month = st.session_state["travel_month"]
    travel_year = st.session_state["travel_year"]

    # Summary card
    st.markdown(f"""
    <div style="padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 12px; color: white; margin: 20px 0;">
        <h3 style="margin: 0; color: white;">📋 Summary</h3>
        <p style="font-size: 18px; margin: 10px 0;">{result.summary}</p>
        <div style="display: flex; gap: 30px; margin-top: 15px;">
            <div>
                <span style="font-size: 12px; opacity: 0.8;">BEST DATES</span><br/>
                <strong>{result.best_travel_dates}</strong>
            </div>
            <div>
                <span style="font-size: 12px; opacity: 0.8;">AVOID</span><br/>
                <strong>{result.avoid_dates}</strong>
            </div>
            <div>
                <span style="font-size: 12px; opacity: 0.8;">SAVINGS</span><br/>
                <strong>{result.estimated_savings}</strong>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Two columns: Price + Recommendations
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("💰 Price Snapshot")
        price = result.price_snapshot
        st.metric("Average Flight Price", price.current_avg_flight)
        st.metric("Price Range", price.price_range)

        if price.price_by_period:
            try:
                fig = render_price_heatmap(price, travel_month, travel_year)
                st.plotly_chart(fig, use_container_width=True)
            except Exception:
                st.write("**Price by Period:**")
                for p in price.price_by_period:
                    color = {"cheap": "🟢", "moderate": "🟡", "expensive": "🔴"}.get(p.label, "⚪")
                    st.write(f"{color} **{p.date_range}**: {p.avg_price} ({p.label})")

    with col_right:
        st.subheader("📌 Booking Recommendations")
        render_recommendations(result.booking_recommendations)

    # Booking Links
    st.subheader("🔗 Book Now — Cheapest Options")
    render_booking_links(result.booking_links)

    # Demand Signals
    st.subheader("⚡ Demand Signals")
    render_alerts(result.demand_signals)

    # Sources
    with st.expander(f"📎 Sources ({len(result.sources)} references)"):
        for url in result.sources:
            st.markdown(f"- [{url}]({url})")

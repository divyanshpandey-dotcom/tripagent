import sys
import os
import time
import json
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from skills.skill_orchestrator import route, execute_plan
from skills.base import SkillResult
from core_events import EventStream, EventType, AgentStatus

st.set_page_config(page_title="TripAgent — AI Travel Advisor", page_icon="✈️", layout="wide")

st.markdown("""
<style>
    .agent-card { padding: 10px; border-radius: 10px; border: 1px solid #e0e0e0; background: white; text-align: center; min-height: 80px; }
    .agent-card.active { border-color: #ffc107; background: #fffdf0; animation: pulse 1.5s infinite; }
    .agent-card.done { border-color: #28a745; background: #f0fff4; }
    @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.7} }
    .agent-name { font-size: 12px; font-weight: 700; }
    .agent-stat { font-size: 18px; font-weight: 700; margin: 2px 0; }
    .agent-label { font-size: 10px; color: #888; }
    .reasoning-box { padding: 12px; background: #f8f4ff; border-radius: 10px; border: 1px solid #d4c5f9; font-size: 13px; margin: 8px 0; }
    .skill-badge { display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 11px; font-weight: 600; margin: 2px; }
    .skill-badge.flight { background: #e3f2fd; color: #1565c0; }
    .skill-badge.hotel { background: #fce4ec; color: #c62828; }
    .skill-badge.itinerary { background: #e8f5e9; color: #2e7d32; }
    .skill-badge.intel { background: #fff3e0; color: #e65100; }
    .skill-badge.booking { background: #f3e5f5; color: #6a1b9a; }
    .skill-badge.compare { background: #e0f2f1; color: #00695c; }
    .compare-table { width: 100%; border-collapse: collapse; margin: 10px 0; }
    .compare-table th,.compare-table td { padding: 8px 12px; border: 1px solid #e0e0e0; text-align: center; }
    .compare-table th { background: #f0f2f6; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# Session state
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.context = {}
    st.session_state.chat_history = []
    st.session_state.all_results = []

SKILL_BADGES = {
    "flight_search": ("✈️", "flight"), "hotel_search": ("🏨", "hotel"),
    "itinerary_planner": ("📋", "itinerary"), "destination_intel": ("🌍", "intel"),
    "best_time_to_book": ("⏰", "booking"), "trip_compare": ("🆚", "compare"),
}

# Header
st.markdown("""
<h1 style="text-align:center;">✈️ TripAgent</h1>
<p style="text-align:center;color:#888;margin-top:-10px;">AI Travel Advisor — powered by multi-skill agent orchestration</p>
""", unsafe_allow_html=True)

# Skill badges
badge_html = '<div style="text-align:center;margin-bottom:10px;">'
for name, (icon, cls) in SKILL_BADGES.items():
    label = name.replace("_", " ").title()
    badge_html += f'<span class="skill-badge {cls}">{icon} {label}</span>'
badge_html += '</div>'
st.markdown(badge_html, unsafe_allow_html=True)
st.divider()


def add_msg(role, content, msg_type="text"):
    st.session_state.messages.append({"role": role, "content": content, "type": msg_type})
    if isinstance(content, str):
        st.session_state.chat_history.append({"role": role, "content": content})


def render_skill_result(result: SkillResult):
    """Render a skill result based on its type."""
    skill = result.skill_name
    data = result.data
    icon, cls = SKILL_BADGES.get(skill, ("🔵", ""))

    if not result.success:
        st.error(f"{icon} {skill}: {result.summary}")
        return

    # Summary card
    st.markdown(f"""
    <div style="padding:14px;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);border-radius:12px;color:white;margin:8px 0;">
        <strong>{icon} {skill.replace('_',' ').title()}</strong><br/>{result.summary}
    </div>""", unsafe_allow_html=True)

    if skill == "flight_search":
        flights = data.get("flights", [])
        if flights:
            for f in flights[:5]:
                st.markdown(f"**{f.get('airline','')}** — {f.get('price','')} | {f.get('departure','')} → {f.get('arrival','')} | {f.get('stops','0')} stops | {f.get('duration','')}")
        cheapest = data.get("cheapest", {})
        if cheapest:
            st.success(f"💰 Cheapest: **{cheapest.get('airline','')}** at **{cheapest.get('price','')}** — {cheapest.get('details','')}")

    elif skill == "hotel_search":
        hotels = data.get("hotels", [])
        if hotels:
            for h in hotels[:5]:
                st.markdown(f"**{h.get('name','')}** — {h.get('price_per_night','')}/night | ⭐ {h.get('rating','')} | {h.get('location','')} | {h.get('highlights','')}")
        best = data.get("best_value", {})
        if best:
            st.success(f"💎 Best value: **{best.get('name','')}** at **{best.get('price_per_night','')}/night** — {best.get('details','')}")

    elif skill == "itinerary_planner":
        itinerary = data.get("itinerary", [])
        for day in itinerary:
            with st.expander(f"📅 Day {day.get('day','')} — {day.get('title','')}"):
                for act in day.get("activities", []):
                    st.markdown(f"**{act.get('time','')}** — {act.get('activity','')} @ {act.get('location','')} ({act.get('duration','')}, {act.get('cost','')})")
                    if act.get("tip"):
                        st.caption(f"💡 {act['tip']}")
        total = data.get("total_estimated_cost", "")
        if total:
            st.info(f"💰 Total estimated activity cost: **{total}**")
        tips = data.get("travel_tips", [])
        if tips:
            st.markdown("**Travel Tips:** " + " • ".join(tips))

    elif skill == "destination_intel":
        visa = data.get("visa", {})
        if visa:
            st.markdown(f"**🛂 Visa:** {'Required' if visa.get('required') else 'Not required'} — {visa.get('type','')} | {visa.get('cost','')} | {visa.get('processing_time','')}")
        weather = data.get("weather", {})
        if weather:
            st.markdown(f"**🌤 Weather:** {weather.get('temperature','')} | {weather.get('rainfall','')} | Best for: {weather.get('best_for','')}")
        events = data.get("festivals_events", [])
        if events:
            st.markdown("**🎉 Events:**")
            for e in events:
                st.markdown(f"- **{e.get('name','')}** ({e.get('date','')}) — {e.get('impact','')}")
        safety = data.get("safety", {})
        if safety:
            st.markdown(f"**🛡 Safety:** {safety.get('level','')} — {', '.join(safety.get('tips',[]))}")
        tips = data.get("local_tips", [])
        if tips:
            st.markdown("**💡 Local Tips:** " + " • ".join(tips))

    elif skill == "best_time_to_book":
        st.markdown(f"**📅 Best dates:** {data.get('best_travel_dates','')}")
        st.markdown(f"**🚫 Avoid:** {data.get('avoid_dates','')}")
        st.markdown(f"**💵 Savings:** {data.get('estimated_savings','')}")
        recs = data.get("booking_recommendations", [])
        for r in recs:
            icon_r = {"high": "✅", "medium": "⚠️", "low": "❓"}.get(r.get("confidence",""), "")
            st.markdown(f"{icon_r} **{r.get('category','').upper()}:** {r.get('action','')} — {r.get('reason','')}")
        signals = data.get("demand_signals", [])
        if signals:
            with st.expander(f"⚡ Demand Signals ({len(signals)})"):
                for s in signals:
                    sev = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(s.get("severity",""), "⚪")
                    st.markdown(f"{sev} **{s.get('event','')}** ({s.get('date','')}) — {s.get('impact','')}")

    elif skill == "trip_compare":
        dests = data.get("destinations", [])
        results_map = data.get("results", {})
        if len(dests) >= 2:
            a, b = dests[0], dests[1]
            a_booking = results_map.get(a, {}).get("booking", {})
            b_booking = results_map.get(b, {}).get("booking", {})
            st.markdown(f"""
            <table class="compare-table">
            <tr><th></th><th>{a}</th><th>{b}</th></tr>
            <tr><td>💰 Price Range</td><td>{a_booking.get('price_snapshot',{}).get('price_range','N/A')}</td><td>{b_booking.get('price_snapshot',{}).get('price_range','N/A')}</td></tr>
            <tr><td>📅 Best Dates</td><td>{a_booking.get('best_travel_dates','N/A')}</td><td>{b_booking.get('best_travel_dates','N/A')}</td></tr>
            <tr><td>🚫 Avoid</td><td>{a_booking.get('avoid_dates','N/A')}</td><td>{b_booking.get('avoid_dates','N/A')}</td></tr>
            <tr><td>💵 Savings</td><td>{a_booking.get('estimated_savings','N/A')}</td><td>{b_booking.get('estimated_savings','N/A')}</td></tr>
            </table>""", unsafe_allow_html=True)

    # Booking links
    if result.booking_links:
        with st.expander("🔗 Booking Links"):
            for bl in result.booking_links:
                if isinstance(bl, dict):
                    st.markdown(f"[{bl.get('platform','')} — {bl.get('price','')}]({bl.get('url','')})")

    # Sources
    if result.sources:
        with st.expander(f"📎 Sources ({len(result.sources)})"):
            for url in result.sources[:10]:
                st.markdown(f"- [{url}]({url})")


def render_live_progress(future, stream, placeholder):
    """Show live agent/skill progress."""
    feed_lines = []
    last_idx = 0

    while not future.done():
        new_events = stream.get_events(since_index=last_idx)
        if new_events:
            last_idx += len(new_events)
            for ev in new_events:
                if ev.event_type == EventType.AGENT_START:
                    feed_lines.append(f"🚀 **{ev.agent}** — {ev.message}")
                elif ev.event_type == EventType.SEARCH_START:
                    feed_lines.append(f"&nbsp;&nbsp;🔎 *\"{ev.message}\"*")
                elif ev.event_type == EventType.SEARCH_RESULT:
                    count = ev.data.get("count", 0)
                    titles = ev.data.get("titles", [])
                    t = ", ".join(t[:35] for t in titles[:2])
                    feed_lines.append(f"&nbsp;&nbsp;✅ {count} results" + (f" — {t}" if t else ""))
                elif ev.event_type == EventType.AGENT_DONE:
                    feed_lines.append(f"✅ **{ev.agent}** — Done")
                elif ev.event_type == EventType.ORCHESTRATOR_THINKING:
                    feed_lines.append(f"🧠 {ev.message}")
                elif ev.event_type == EventType.ORCHESTRATOR_DONE:
                    feed_lines.append(f"✅ **Orchestrator** — Complete")
            placeholder.markdown("<br/>".join(feed_lines[-15:]), unsafe_allow_html=True)
        time.sleep(0.3)

    # Final events
    for ev in stream.get_events(since_index=last_idx):
        if ev.event_type == EventType.ORCHESTRATOR_DONE:
            feed_lines.append(f"✅ **Orchestrator** — Complete")
    placeholder.markdown("<br/>".join(feed_lines[-15:]), unsafe_allow_html=True)

    all_ev = stream.get_all_events()
    searches = sum(1 for e in all_ev if e.event_type == EventType.SEARCH_START)
    results_count = sum(e.data.get("count", 0) for e in all_ev if e.event_type == EventType.SEARCH_RESULT)
    return searches, results_count


# === WELCOME ===
if not st.session_state.messages:
    add_msg("assistant", "Welcome! I'm **TripAgent** — your AI travel advisor.\n\nI can help you with:\n- ✈️ **Find flights** — Search and compare prices\n- 🏨 **Find hotels** — Best deals with ratings\n- ⏰ **Best time to book** — Price predictions and booking advice\n- 📋 **Plan itinerary** — Day-by-day travel plans\n- 🌍 **Destination intel** — Visa, weather, festivals, tips\n- 🆚 **Compare trips** — Side-by-side destination comparison\n\nJust tell me what you need!")

# === RENDER HISTORY ===
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["type"] == "text":
            st.markdown(msg["content"])
        elif msg["type"] == "results":
            for r in msg["content"]:
                render_skill_result(r)

# === CHAT INPUT ===
user_input = st.chat_input("Ask me anything about travel...")

if user_input:
    add_msg("user", user_input)
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        # Route to skills
        with st.spinner("Thinking..."):
            response = route(user_input, st.session_state.chat_history, st.session_state.context)

        plan = response.get("plan", [])
        message = response.get("message", "")
        need_input = response.get("need_input", False)

        if not plan or need_input:
            # Just a message (question or chat)
            st.markdown(message)
            add_msg("assistant", message)
        else:
            # Show plan
            skill_names = [s["skill"] for s in plan]
            badges = " ".join(f'<span class="skill-badge {SKILL_BADGES.get(s,("",""))[1]}">{SKILL_BADGES.get(s,("🔵",""))[0]} {s.replace("_"," ").title()}</span>' for s in skill_names)
            st.markdown(f"{message}\n\nSkills: {badges}", unsafe_allow_html=True)

            # Execute with live progress
            stream = EventStream()
            progress_placeholder = st.empty()

            executor = ThreadPoolExecutor(max_workers=1)
            future = executor.submit(execute_plan, plan, stream)

            searches, results_count = render_live_progress(future, stream, progress_placeholder)

            skill_results = future.result()
            executor.shutdown(wait=False)

            # Reasoning
            st.markdown(f"""<div class="reasoning-box">
            🧠 <strong>Orchestration:</strong> Routed to {len(plan)} skill(s) → {searches} web searches → {results_count} results → synthesized
            </div>""", unsafe_allow_html=True)

            # Render each skill result
            for r in skill_results:
                render_skill_result(r)

                # Update context from results
                if r.skill_name == "best_time_to_book":
                    st.session_state.context.update({
                        "last_destination": r.data.get("route", ""),
                        "last_month": r.data.get("travel_month", ""),
                    })

            st.session_state.all_results.extend(skill_results)
            add_msg("assistant", skill_results, "results")

            st.markdown("*What else would you like to know? Try different dates, compare destinations, find hotels, or plan an itinerary.*")

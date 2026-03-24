# Build Tracker — Best Time to Book Predictor

## Status: IN PROGRESS (Steps 1-7 complete)

---

## Step 1: Project Setup ✅
- [x] Initialize Python project (pyproject.toml, dependencies)
- [x] Set up .env.example with required API keys (ANTHROPIC_API_KEY, TAVILY_API_KEY)
- [x] Create folder structure (agents/, search/, models/, ui/, examples/, tests/)
- [x] Install dependencies: claude-agent-sdk, tavily-python, streamlit, plotly, pydantic
- [x] Created .venv with Python 3.11

## Step 2: Web Search Wrapper ✅
- [x] Create `search/web_search.py` — Tavily API wrapper
- [x] Implement search function: query in, structured results out (title, url, content, score)
- [x] Implement search_batch for multiple queries
- [x] Imports verified

## Step 3: Pydantic Schemas ✅
- [x] Create `models/schemas.py`
- [x] Define: TripQuery (origin, destination, travel_month, budget)
- [x] Define: PriceSnapshot + PriceDateRange (avg_price, cheapest_dates, expensive_dates, price_range)
- [x] Define: DemandSignal (event, date, impact, severity)
- [x] Define: BookingRecommendation (action, reason, confidence)
- [x] Define: PredictionResult (full output combining all above)
- [x] Schemas validated with test data

## Step 4: Price Scanner Agent ✅
- [x] Create `agents/price_scanner.py`
- [x] Implement search queries for current flight/hotel prices
- [x] Returns raw context + source URLs for orchestrator to parse
- [ ] Test standalone with sample route (needs TAVILY_API_KEY)

## Step 5: Demand Signal Agent ✅
- [x] Create `agents/demand_signal.py`
- [x] Implement search queries for festivals, holidays, peak seasons, weather
- [x] Returns raw context + source URLs for orchestrator to parse
- [ ] Test standalone with sample destination + month (needs TAVILY_API_KEY)

## Step 6: Booking Window Agent ✅
- [x] Create `agents/booking_window.py`
- [x] Implement search queries for advance booking patterns, airline sales
- [x] Returns raw context + source URLs for orchestrator to parse
- [ ] Test standalone with sample route (needs TAVILY_API_KEY)

## Step 7: Orchestrator Agent ✅
- [x] Create `agents/orchestrator.py`
- [x] Parse user natural language query into TripQuery (via Claude)
- [ ] Spawn 3 sub-agents in parallel (price, demand, booking)
- [x] Spawn 3 sub-agents in parallel (ThreadPoolExecutor)
- [x] Consolidate results into PredictionResult via Claude
- [x] Generate human-readable recommendation summary
- [x] Add source URLs for traceability
- [x] CLI entry point with formatted output
- [x] Test end-to-end with sample query (HYD → Bali, April 2026) — SUCCESS

## Step 8: Streamlit UI ✅
- [x] Create `ui/app.py` — main Streamlit app
- [x] Input form: From, To, Travel Month, Year, Analyze button
- [x] Create `ui/components/heatmap.py` — Plotly calendar heatmap (price by date)
- [x] Create `ui/components/alerts.py` — demand signal alert cards
- [x] Create `ui/components/recommendation.py` — booking recommendation display
- [x] Loading states while agents are searching (st.status)
- [x] Source attribution links in expander
- [x] Summary card with gradient background
- [x] Added .gitignore

## Step 9: README + Examples
- [ ] Write README.md with project description, architecture diagram, setup instructions
- [ ] Add demo GIF/screenshot
- [ ] Generate example outputs (bali_april.json, europe_summer.json)
- [ ] Add "Why this matters for OTAs" section in README

## Step 10: Testing + Polish
- [ ] Create `tests/test_orchestrator.py` — end-to-end test
- [ ] Test with 3+ different routes/dates
- [ ] Handle edge cases: invalid city, past dates, no results found
- [ ] Add eval metrics: source count, recommendation confidence scoring
- [ ] Clean up code, add docstrings to public functions

---

## Dependencies

```
claude-agent-sdk
tavily-python
streamlit
plotly
pydantic
python-dotenv
```

## API Keys Required

| Key | Source | Free Tier |
|---|---|---|
| ANTHROPIC_API_KEY | console.anthropic.com | Pay-per-use |
| TAVILY_API_KEY | tavily.com | 1000 searches/month free |

---

## Notes

- Each step should be testable independently before moving to the next
- Sub-agents should work standalone before wiring into orchestrator
- Keep web search queries focused — max 3-4 queries per agent to stay within free tier
- All prices/recommendations must link back to source URLs (Explainable AI)

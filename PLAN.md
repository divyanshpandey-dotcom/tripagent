# TripAgent — Agentic Travel Planner with Live Web Search

## Vision

An open-source multi-agent travel planner that searches the web in real-time to find flights, hotels, and activities, then builds optimized itineraries within budget constraints. No static data, no pre-built indexes — the agent goes out and finds information like a real travel agent.

## Target Audience

OTAs (Online Travel Agencies) — Agoda, Booking.com, MakeMyTrip, etc. This project demonstrates production-level understanding of LLM-powered travel products.

---

## Core Idea

```
User: "Plan a 5-day trip to Bali for 2 people, budget $1500,
       departing from Hyderabad, April 10-15,
       interested in beaches and temples"

Agent:
  1. Searches web for flights HYD → Bali (April 10-15)
  2. Compares prices across sources
  3. Searches web for hotels in Bali within remaining budget
  4. Searches for top activities (beaches, temples) with costs
  5. Builds day-by-day itinerary optimized for:
     - Budget constraints
     - Geographic proximity (no zigzagging)
     - Opening hours / best time to visit
     - Travel time between locations
  6. Returns complete plan with cost breakdown
```

---

## Architecture: 4-Agent Swarm

```
User Query (natural language)
    |
    v
+------------------------------+
|  ORCHESTRATOR AGENT          |
|  - Parses intent             |
|  - Extracts: destination,    |
|    dates, budget, interests, |
|    departure city, travelers |
|  - Budget allocation:        |
|    40% flights, 35% hotels,  |
|    25% activities            |
|  - Delegates & consolidates  |
+------+-----------------------+
       | spawns 3 sub-agents
       +--------------------------------+
       |                                |
       v                                v
+------------------+   +----------------------+
|  FLIGHT AGENT    |   |  HOTEL AGENT         |
|                  |   |                      |
|  Web searches:   |   |  Web searches:       |
|  - Google Flights|   |  - Booking.com       |
|  - Skyscanner    |   |  - Agoda             |
|  - Kayak         |   |  - Hotels.com        |
|                  |   |                      |
|  Returns:        |   |  Returns:            |
|  Top 3 options   |   |  Top 3 options       |
|  with prices,    |   |  with prices,        |
|  times, airlines |   |  ratings, location   |
+------------------+   +----------------------+
       |                                |
       |    +----------------------+    |
       |    |  ITINERARY AGENT     |    |
       |    |                      |    |
       |    |  Web searches:       |    |
       |    |  - Top things to do  |    |
       |    |  - Restaurant recs   |    |
       |    |  - Local transport   |    |
       |    |  - Entry fees        |    |
       |    |  - Travel blogs      |    |
       |    |                      |    |
       |    |  Builds:             |    |
       |    |  - Day-by-day plan   |    |
       |    |  - Route optimization|    |
       |    |  - Time slots        |    |
       |    +----------+-----------+    |
       |               |                |
       v               v                v
+-----------------------------------------+
|  ORCHESTRATOR consolidates:             |
|                                         |
|  FLIGHTS: Option A ($320), B ($380)     |
|  HOTELS: Option A ($45/n), B ($62/n)    |
|  ITINERARY:                             |
|    Day 1: Arrival -> Check-in -> Kuta   |
|    Day 2: Uluwatu Temple -> Padang Beach|
|    Day 3: Ubud Rice Terraces -> Monkey..|
|    ...                                  |
|  TOTAL: $1,420 / $1,500 budget          |
|                                         |
|  Returns structured JSON + readable plan|
+-----------------------------------------+
```

---

## Tech Stack

| Component | Tool | Why |
|---|---|---|
| Agent framework | Claude Agent SDK | Production-grade, differentiator |
| Web search | Tavily API (free tier) or SerpAPI | Structured search results |
| LLM | Claude | Best for agentic reasoning |
| Orchestration | Python | Core language |
| Output | Structured JSON + Markdown | Parseable + readable |
| Demo UI | Streamlit | Quick, visual |
| Eval | Custom eval suite | Itinerary quality scoring |

---

## Eyeball Features (OTA-Focused)

### Feature 1: Price Drop Watchdog Agent

```
User: "Watch flights HYD -> Bangkok for April 10-15, alert me if price drops below 15,000"

Agent:
  - Searches prices every 6 hours
  - Tracks price history across sources
  - Sends alert: "IndiGo HYD->BKK dropped from 18,200 -> 13,800 (24% drop)
                   Historical low: 12,500 | Avg: 17,000
                   Prediction: Likely to rise in 3 days -- book now"
```

**Why OTAs love this:** Price intelligence is how OTAs make money. Shows understanding of price volatility, demand patterns, and urgency-driven conversion.

---

### Feature 2: Hidden City / Hack Fare Finder

The agent finds creative routing that's cheaper than direct flights.

```
User: "Cheapest way to get from Hyderabad to Bali, April 10"

Agent finds:
  Option A: HYD -> DPS direct -- 22,000
  Option B: HYD -> KUL -> DPS (via Malaysia) -- 14,500
  Option C: HYD -> BKK (layover 18h) -> DPS -- 11,800
            "18h Bangkok layover = free half-day in Bangkok.
             I've planned a mini-itinerary for the layover."
```

**Why OTAs love this:** Deep understanding of travel inventory, creative routing logic, multi-step reasoning.

---

### Feature 3: "Best Time to Book" Predictor

```
User: "When should I book Bali for April?"

Agent:
  - Searches current prices
  - Searches historical price patterns from web (blogs, fare trackers)
  - Analyzes: festival season? demand spike? airline sale patterns?

  Output:
  "Based on historical patterns for HYD->Bali in April:
   - Book flights: 6-8 weeks before (mid-Feb) -- avg 23% cheaper
   - Book hotels: 3-4 weeks before -- prices stable until 2 weeks out
   - Avoid: booking during Nyepi festival week (prices spike 40%)
   - Current price trend: Rising -- book within this week"
```

**Why OTAs love this:** Demand forecasting + pricing intelligence is core OTA infrastructure.

---

### Feature 4: Live Competitor Price Comparison Dashboard

```
Hotel: The Mulia Resort, Bali | April 10-15

+-------------+----------+------------+----------+
| Source       | Price/n  | Total      | Perks    |
+-------------+----------+------------+----------+
| Agoda       | $185     | $925       | Free wifi|
| Booking.com | $192     | $960       | Free canc|
| Hotels.com  | $188     | $940       | Rewards  |
| Direct      | $195     | $975       | Breakfast|
| MakeMyTrip  | $178     | $890    *  | Coupon   |
+-------------+----------+------------+----------+

Best deal: MakeMyTrip at $890 (but no free cancellation)
Best value: Booking.com at $960 (free cancellation worth $70 risk)
```

**Why OTAs love this:** Competitive intelligence -- the backbone of OTA strategy.

---

### Feature 5: Group Trip Splitter + Consensus Builder

```
User: "Plan a trip for 4 friends.
       Person A: budget 30K, wants beaches
       Person B: budget 50K, wants nightlife
       Person C: budget 25K, wants temples
       Person D: budget 40K, wants food tours"

Agent:
  - Finds destination satisfying max overlap (Bali -- all 4)
  - Plans itinerary mixing interests across days
  - Splits costs fairly:
    - Shared costs (hotel, transport): split equally
    - Individual costs: per-person based on their picks
  - Generates per-person cost breakdown
  - Handles constraint: plan within lowest budget OR suggest upgrades
```

**Why OTAs love this:** Group bookings = higher AOV (Average Order Value). Unsolved UX problem.

---

### Feature 6: "What If" Scenario Engine

```
User: "What if I shift my trip by 3 days?"
Agent: "Shifting to April 13-18 saves 4,200 on flights
        but hotel prices go up 1,800. Net saving: 2,400"

User: "What if I add Kuala Lumpur as a stopover?"
Agent: "Adding 2 days in KL: Flights actually 3,000 cheaper
        (multi-city routing). Hotel: 2,400 extra.
        Net: 600 cheaper AND you see an extra city."

User: "What if budget goes up to $2000?"
Agent: "With $500 extra: Upgrade hotel from 3* to 4* ($180 more),
        Add scuba diving day ($120), Add sunset dinner cruise ($90).
        Remaining buffer: $110"
```

**Why OTAs love this:** Upsell/cross-sell engine. "What if" scenarios drive higher bookings and directly increase revenue.

---

### Feature 7: Visa + Travel Requirement Checker

```
User: "Plan trip from India to Vietnam"

Agent auto-checks:
  - Visa: E-visa available, $25, 3-day processing
  - Passport: Must be valid 6+ months beyond travel date
  - Vaccination: None required, but Hep-A recommended
  - Currency: VND, best to withdraw at airport ATM
  - SIM: Tourist SIM at airport, ~$5 for 30GB

  -> Auto-adds visa processing time to planning timeline
  -> Warns if travel dates are too close for visa processing
```

**Why OTAs love this:** Reduces booking abandonment. Users drop off when they discover visa issues mid-booking.

---

## Smart Sub-Features

### Budget-Aware Planning
```
Total budget: $1500
+-- Flights: $600 (40%) -> searches within this cap
+-- Hotels: $525 (35%) -> $105/night for 5 nights
+-- Activities: $375 (25%) -> ~$75/day
+-- Buffer: reallocates savings from flights to activities
```

### Geographic Route Optimization
- Groups nearby attractions by day
- Minimizes travel time between stops
- Accounts for morning/afternoon/evening suitability
- Avoids backtracking across the city

### Multi-Turn Refinement
```
User: "Day 3 looks packed, can you make it more relaxed?"
Agent: Replans Day 3 with fewer stops, moves overflow to Day 4

User: "Can we stay somewhere closer to the beach?"
Agent: Re-searches hotels near beach area, updates itinerary
```

### Eval Framework
```python
eval_metrics = {
    "budget_accuracy": abs(total_cost - budget) / budget,  # < 10%
    "geographic_coherence": avg_distance_between_daily_stops,
    "interest_coverage": matched_interests / total_interests,
    "time_feasibility": no_overlapping_slots,
    "source_attribution": every_price_has_url,  # Explainable AI
}
```

---

## Repo Structure

```
tripagent/
+-- agents/
|   +-- orchestrator.py     # Main planner, intent parsing, budget allocation
|   +-- flight_agent.py     # Web search for flights, price comparison
|   +-- hotel_agent.py      # Web search for hotels, rating + price ranking
|   +-- itinerary_agent.py  # Activities, route optimization, day planning
+-- search/
|   +-- web_search.py       # Tavily/SerpAPI wrapper
|   +-- result_parser.py    # Extract structured data from search results
+-- planning/
|   +-- budget.py           # Budget allocation & rebalancing
|   +-- route_optimizer.py  # Geographic clustering, minimize travel time
|   +-- scheduler.py        # Time slot assignment, conflict resolution
+-- eval/
|   +-- metrics.py          # Quality scoring (budget, geography, coverage)
|   +-- test_cases.py       # Standard trip scenarios for regression
|   +-- traceability.py     # Source URLs for every price/recommendation
+-- ui/
|   +-- app.py              # Streamlit demo
+-- examples/
|   +-- bali_budget.md      # Example output
|   +-- europe_multi_city.md
+-- README.md
+-- pyproject.toml
```

---

## Build Phases

### Phase 1 (Weekend 1) — Core Planner
- Orchestrator + Flight Agent + Hotel Agent with web search
- Input a query, get flight + hotel options with real prices
- Budget allocation logic

### Phase 2 (Weekend 2) — Full Itinerary
- Itinerary Agent + route optimization + budget rebalancing
- Full day-by-day plan output
- Price comparison across sources
- "What If" scenario engine

### Phase 3 (Weekend 3) — Polish + Viral Features
- Streamlit UI
- Eval framework
- Price drop watchdog
- Multi-turn refinement
- Group trip splitter
- Comparison mode (Bali vs Phuket)

### Phase 4 (Add-on)
- Visa/requirements checker
- Best time to book predictor
- Hidden city fare finder

---

## README Pitch (for GitHub)

> **TripAgent** -- An open-source multi-agent travel planner that searches the web in real-time to find flights, hotels, and activities, then builds optimized itineraries within budget constraints.
>
> Unlike other travel AI projects, TripAgent:
> - Uses **live web search** -- real prices, not hallucinated numbers
> - **Compares across OTAs** -- finds the best deal, not just one source
> - Supports **"What If" scenarios** -- shift dates, change budget, add cities
> - **Price intelligence** -- tracks trends, predicts best booking window
> - Every recommendation has a **source URL** -- full traceability
> - **Multi-agent architecture** -- not a single prompt chain

---

## Why This Wins for OTA Interviews

1. It's literally their product -- mini version of what they're building
2. Multi-agent with Claude Agent SDK -- not just a simple chatbot
3. Real web search, real prices -- not mocked, not toy examples
4. Eval framework -- shows production mindset
5. Business features (price comparison, what-if, group trips) -- shows OTA domain understanding
6. Source attribution for every recommendation -- Explainable AI expertise
7. Open source -- they can read code quality

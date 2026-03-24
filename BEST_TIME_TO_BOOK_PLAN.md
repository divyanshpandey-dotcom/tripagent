# Best Time to Book Predictor — Implementation Plan

## Overview

A multi-agent system that predicts the optimal time to book flights and hotels for a given route and travel dates. Uses live web search (no static data) to analyze current prices, demand signals, and historical booking patterns to deliver actionable recommendations.

## How It Works

User says: "I want to fly from Hyderabad to Bali in April 2026"

The agent:
1. Searches current flight + hotel prices across dates in April
2. Searches historical pricing patterns — travel blogs, fare trackers, forums
3. Searches for demand signals — festivals, holidays, peak seasons, events
4. Searches airline sale patterns — when do airlines typically run sales for this route
5. Combines all signals into a recommendation

---

## Architecture: 3 Research Agents + 1 Orchestrator

```
User Query: "Best time to book Hyderabad to Bali, April 2026"
    |
    v
+----------------------------------+
|  ORCHESTRATOR                    |
|  Parses: origin, destination,    |
|  travel month, trip type         |
|  Delegates to 3 research agents  |
+------+-------+-------+----------+
       |       |       |
       v       v       v
+----------+ +----------+ +-----------+
| PRICE    | | DEMAND   | | BOOKING   |
| SCANNER  | | SIGNAL   | | WINDOW    |
| AGENT    | | AGENT    | | AGENT     |
+----------+ +----------+ +-----------+
       |       |       |
       v       v       v
+------------------------------------------+
|  ORCHESTRATOR consolidates all findings  |
|  into a single recommendation            |
+------------------------------------------+
```

### Price Scanner Agent

Searches for current prices across the travel month.

```
Search queries:
- "flights Hyderabad to Bali April 2026 prices"
- "cheap flights HYD DPS April 2026"
- "Hyderabad to Bali flight price calendar April"
- "skyscanner Hyderabad Bali April 2026"

Extracts: price ranges by date window, cheapest days, most expensive days
```

### Demand Signal Agent

Searches for events, festivals, seasons that affect prices.

```
Search queries:
- "Bali April 2026 events festivals holidays"
- "Bali peak season months"
- "India school holidays April 2026"
- "Bali weather April"
- "Bali tourist season when to avoid crowds"

Extracts: festival dates, peak/off-peak classification, weather suitability
```

### Booking Window Agent

Searches for optimal advance booking patterns.

```
Search queries:
- "best time to book flights to Bali from India"
- "how far in advance to book Bali hotels"
- "airline sale patterns India to Southeast Asia 2026"
- "flight price trends weeks before departure Bali"
- "Agoda Booking.com hotel price drop pattern"

Extracts: optimal advance booking window, sale patterns, price trend direction
```

---

## Output Format

```json
{
  "route": "HYD -> DPS (Bali)",
  "travel_month": "April 2026",
  "price_snapshot": {
    "current_avg_flight": "$380",
    "cheapest_dates": ["Apr 21-26"],
    "most_expensive_dates": ["Apr 10-14"],
    "price_range": "$310 - $520"
  },
  "demand_signals": [
    {"event": "Nyepi", "date": "Apr 12", "impact": "prices spike 40%"},
    {"event": "India school holidays", "dates": "Apr 1-15", "impact": "higher demand"},
    {"event": "Dry season", "impact": "positive - good weather"}
  ],
  "booking_recommendation": {
    "flights": {
      "action": "Book this week",
      "reason": "6-week sweet spot, prices trending up",
      "confidence": "high"
    },
    "hotels": {
      "action": "Wait 2 more weeks",
      "reason": "Prices stable until 2 weeks before travel",
      "confidence": "medium"
    }
  },
  "best_travel_dates": "April 21-26",
  "avoid_dates": "April 10-14 (Nyepi festival)",
  "estimated_savings": "23% vs booking last minute",
  "sources": ["url1", "url2", "url3"]
}
```

---

## Streamlit UI Design

```
+--------------------------------------------------+
|  Best Time to Book Predictor                     |
+--------------------------------------------------+
|  From: [Hyderabad]  To: [Bali]                   |
|  Travel Month: [April 2026]                      |
|  [Analyze]                                       |
+--------------------------------------------------+
|                                                  |
|  PRICE HEATMAP (April 2026)                     |
|  Mon Tue Wed Thu Fri Sat Sun                     |
|       1   2   3   4   5   6   <- green (cheap)  |
|   7   8   9  10  11  12  13   <- red (expensive) |
|  14  15  16  17  18  19  20   <- yellow          |
|  21  22  23  24  25  26  27   <- green (best)    |
|  28  29  30                                      |
|                                                  |
|  ALERTS                                          |
|  ! Nyepi Festival Apr 12 -- expect 40% spike    |
|  ! Indian school holidays Apr 1-15              |
|  * Dry season -- great weather                   |
|                                                  |
|  RECOMMENDATION                                  |
|  Flights: Book NOW (6-week sweet spot)           |
|  Hotels: Wait until Mar 20                       |
|  Best dates: Apr 21-26 ($310 avg)                |
|  Potential savings: 23% vs last-minute           |
+--------------------------------------------------+
```

---

## Tech Stack

| Component | Choice | Reason |
|---|---|---|
| Agent framework | Claude Agent SDK | Production-grade, resume differentiator |
| Web search | Tavily API (free: 1000 searches/month) | Structured search results, no scraping |
| LLM | Claude Sonnet (sub-agents), Claude for orchestrator | Fast + cheap for parallel research |
| UI | Streamlit | Quick demo, visual |
| Charts | Plotly | Interactive heatmap |
| Schemas | Pydantic | Structured output validation |
| Python | 3.11+ | Core language |

---

## File Structure

```
tripagent/
+-- agents/
|   +-- orchestrator.py        # Main coordinator
|   +-- price_scanner.py       # Current price research
|   +-- demand_signal.py       # Festival/event/season research
|   +-- booking_window.py      # Advance booking pattern research
+-- search/
|   +-- web_search.py          # Tavily wrapper
+-- models/
|   +-- schemas.py             # Pydantic models for structured output
+-- ui/
|   +-- app.py                 # Streamlit app
|   +-- components/
|       +-- heatmap.py         # Price calendar heatmap
|       +-- alerts.py          # Demand signal alerts
|       +-- recommendation.py  # Booking recommendation card
+-- examples/
|   +-- bali_april.json        # Sample output
+-- tests/
|   +-- test_orchestrator.py
+-- .env.example
+-- pyproject.toml
+-- README.md
```

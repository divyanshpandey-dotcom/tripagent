# TripAgent — Best Time to Book Predictor

A multi-agent AI system that predicts the optimal time to book flights and hotels by searching the web in real-time. No static data, no pre-built indexes — the agents go out and find information like a real travel advisor.

**Live demo:** Run locally with `streamlit run ui/app.py`

## What It Does

Give it a route and travel month:

```
"Best time to book flights from Hyderabad to Bali in April 2026"
```

It returns:
- Real-time flight/hotel prices from multiple sources
- Festival and holiday alerts that spike prices
- Optimal advance booking window
- Direct booking links to the cheapest options
- Every recommendation backed by source URLs

## Architecture

Three research agents run in parallel, each searching the web for different signals. An orchestrator consolidates everything into a single actionable prediction.

```
User Query: "Hyderabad to Bali, April 2026"
    │
    ▼
┌──────────────────────────────────┐
│         ORCHESTRATOR             │
│  Parses intent, delegates,      │
│  consolidates via Claude LLM    │
└──────┬───────┬───────┬──────────┘
       │       │       │
       ▼       ▼       ▼         (parallel execution)
┌──────────┐ ┌──────────┐ ┌──────────┐
│  PRICE   │ │ DEMAND   │ │ BOOKING  │
│ SCANNER  │ │ SIGNAL   │ │ WINDOW   │
│          │ │          │ │          │
│ Searches │ │ Searches │ │ Searches │
│ current  │ │ festivals│ │ advance  │
│ flight & │ │ holidays │ │ booking  │
│ hotel    │ │ peak     │ │ patterns │
│ prices   │ │ seasons  │ │ airline  │
│          │ │ weather  │ │ sales    │
└──────────┘ └──────────┘ └──────────┘
       │       │       │
       ▼       ▼       ▼
┌──────────────────────────────────┐
│  ORCHESTRATOR consolidates:     │
│                                  │
│  ✈ Price snapshot by date range  │
│  📅 Demand signals & alerts      │
│  ⏰ Book now vs wait advice      │
│  🔗 Direct booking links         │
│  📎 Source URLs for every claim   │
└──────────────────────────────────┘
```

## Sample Output

```
Route: Hyderabad -> Bali | April 2026

PRICE SNAPSHOT
  Average flight: $145-289 USD
  Price range: $145 - $452 USD

DEMAND SIGNALS
  🔴 Bali Spirit Festival (Apr 15-19) — prices spike in Ubud
  🔴 Ubud Food Festival (Apr 22-26) — peak hotel demand
  🟡 Indian school holidays (Apr 1-15) — higher demand from India

BOOKING RECOMMENDATIONS
  ✅ FLIGHTS: Book now (6-week sweet spot, prices trending up)
  ⚠️ HOTELS: Book now for festival periods, wait for non-festival dates

BEST DATES: April 1-14 (before major festivals)
AVOID: April 15-26 (two overlapping festivals)
ESTIMATED SAVINGS: 15-20% vs last-minute booking

SOURCES: 7 verified references
```

## Tech Stack

| Component | Tool |
|---|---|
| Agent Orchestration | Claude (Anthropic API) |
| Web Search | Tavily API |
| Language | Python 3.11+ |
| UI | Streamlit |
| Charts | Plotly |
| Schemas | Pydantic |

## Project Structure

```
tripagent/
├── agents/
│   ├── orchestrator.py        # Coordinator — parses queries, runs agents, consolidates
│   ├── price_scanner.py       # Searches current flight & hotel prices
│   ├── demand_signal.py       # Finds festivals, holidays, peak seasons
│   └── booking_window.py      # Researches advance booking patterns
├── search/
│   └── web_search.py          # Tavily API wrapper
├── models/
│   └── schemas.py             # Pydantic models for structured output
├── ui/
│   ├── app.py                 # Streamlit app
│   └── components/
│       ├── heatmap.py         # Price calendar heatmap
│       ├── alerts.py          # Demand signal alert cards
│       ├── recommendation.py  # Booking recommendation display
│       └── booking_links.py   # Clickable booking links
├── .env.example
├── pyproject.toml
└── README.md
```

## Setup

### 1. Clone and create virtual environment

```bash
git clone https://github.com/divyanshpandey-dotcom/tripagent.git
cd tripagent
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install claude-agent-sdk tavily-python streamlit plotly pydantic python-dotenv anthropic
```

### 3. Set up API keys

```bash
cp .env.example .env
```

Edit `.env` and add your keys:

```
ANTHROPIC_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
```

- **Anthropic API key:** [console.anthropic.com](https://console.anthropic.com)
- **Tavily API key:** [tavily.com](https://tavily.com) (free tier: 1,000 searches/month)

### 4. Run

**Streamlit UI:**
```bash
streamlit run ui/app.py
```

**CLI:**
```bash
python agents/orchestrator.py "Best time to book flights from Delhi to Bangkok in May 2026"
```

## How It Works

1. **Query Parsing** — Claude extracts origin, destination, month, year from natural language
2. **Parallel Research** — Three agents search the web simultaneously via Tavily:
   - **Price Scanner:** Searches for current flight/hotel prices across booking platforms
   - **Demand Signal:** Finds festivals, holidays, school breaks, weather patterns
   - **Booking Window:** Researches optimal advance booking timing and airline sale patterns
3. **Consolidation** — Claude synthesizes all research into a structured prediction with:
   - Price ranges by date period
   - Demand signals ranked by severity
   - Actionable booking recommendations with confidence levels
   - Direct booking links to cheapest options
4. **Source Attribution** — Every price and recommendation links back to its source URL

## Key Design Decisions

- **No static data** — All information comes from live web search, ensuring prices and events are current
- **Parallel execution** — Three agents run simultaneously via ThreadPoolExecutor, reducing total latency
- **Structured output** — Pydantic schemas validate every response, preventing malformed results
- **Fallback booking links** — Even if the LLM doesn't extract direct URLs, the system generates search links to Google Flights, Skyscanner, MakeMyTrip, and ixigo
- **Source traceability** — Every claim is traceable to a URL, following Explainable AI principles

## Roadmap

- [ ] Price Drop Watchdog — monitor prices and alert on drops
- [ ] "What If" Scenario Engine — shift dates, change budget, add cities
- [ ] Multi-city Trip Planning — combine multiple destinations
- [ ] Group Trip Splitter — handle different budgets and interests
- [ ] Visa & Requirements Checker — auto-check entry requirements
- [ ] Competitor Price Comparison Dashboard

## License

MIT

---

Built by [Divyansh Pandey](https://www.linkedin.com/in/divyansh-pandey-bb125a187/)

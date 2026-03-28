# TripAgent — AI Travel Advisor

A multi-skill agentic travel planner that searches the web in real-time to help you find flights, hotels, optimal booking times, travel intel, and full itineraries — all through a conversational chat interface.

No static data. No pre-built indexes. The agent goes out and finds information like a real travel advisor.

## What Makes This Different

Most travel AI projects are a single prompt → ChatGPT → text output. TripAgent is an **agentic system** with:

- **Skill-based architecture** — 6 modular skills, each with its own tools and prompts. An LLM-powered orchestrator routes queries to the right skill(s).
- **Live web search** — Every price, festival date, and visa requirement comes from real-time Tavily web search. No hallucinated prices.
- **Multi-skill chaining** — Complex queries like "Plan a trip to Bali" automatically chain: best time to book → flight search → hotel search → itinerary planner.
- **Source attribution** — Every recommendation links back to its source URL. Full traceability.
- **Conversational UI** — Chat-based interface with live agent activity feed showing the orchestration in real-time.

## Skills

| Skill | What it does | Example query |
|-------|-------------|---------------|
| ✈️ Flight Search | Search and compare flights across OTAs | "Find flights from Delhi to Bali in April" |
| 🏨 Hotel Search | Find hotels with pricing, ratings, booking links | "Hotels near beach in Goa under $100/night" |
| ⏰ Best Time to Book | Predict optimal booking timing with price forecasts | "When should I book Hyderabad to Bangkok?" |
| 📋 Itinerary Planner | Build day-by-day plans with activities and costs | "Plan a 5-day itinerary for Bangkok" |
| 🌍 Destination Intel | Visa, weather, festivals, safety, local tips | "Do I need a visa for Vietnam from India?" |
| 🆚 Trip Compare | Side-by-side destination comparison | "Compare Bali vs Phuket for April" |

## Architecture

```
User: "Plan a 5-day trip to Bali from Hyderabad in April"
  │
  ▼
┌─────────────────────────────────────────────┐
│            SKILL ORCHESTRATOR               │
│                                             │
│  Claude classifies intent, extracts params, │
│  builds execution plan:                     │
│                                             │
│  1. best_time_to_book (find cheapest dates) │
│  2. flight_search (find flights)            │
│  3. hotel_search (find hotels)              │
│  4. itinerary_planner (build day plan)      │
└──────┬──────┬──────┬──────┬────────────────┘
       │      │      │      │
       ▼      ▼      ▼      ▼    (executed sequentially)
   ┌──────┐┌──────┐┌──────┐┌──────┐
   │⏰ BTB ││✈️ FLT││🏨 HTL││📋 ITN│  Each skill:
   │      ││      ││      ││      │  1. Builds search queries
   │3 web ││3 web ││3 web ││4 web │  2. Searches web via Tavily
   │search││search││search││search│  3. Analyzes with Claude
   └──────┘└──────┘└──────┘└──────┘  4. Returns structured result
       │      │      │      │
       ▼      ▼      ▼      ▼
┌─────────────────────────────────────────────┐
│  CHAT UI — Results rendered in conversation │
│                                             │
│  - Summary cards with key metrics           │
│  - Live activity feed (watch agents work)   │
│  - Booking links to cheapest options        │
│  - Source URLs for every claim              │
│  - Quick actions: refine, compare, rebook   │
└─────────────────────────────────────────────┘
```

## Skill Orchestrator — How Routing Works

The orchestrator reads all skill manifests (name, description, triggers, required inputs) and uses Claude to:

1. **Classify intent** — What does the user want?
2. **Extract parameters** — Origin, destination, dates, budget from natural language
3. **Build execution plan** — Which skill(s) to run, in what order
4. **Chain skills** — Complex queries trigger multiple skills sequentially

```
"Compare Bali vs Phuket"     → trip_compare (chains best_time_to_book + destination_intel)
"Visa for Thailand"          → destination_intel (single skill)
"Cheapest flights to Bangkok"→ flight_search (single skill)
"Plan a trip to Bali"        → best_time_to_book → flight_search → hotel_search → itinerary_planner
```

## Sample Output — Best Time to Book

```
Route: Hyderabad → Bali | April 2026

PRICE SNAPSHOT
  Average flight: $145-289 USD
  Price range: $145 - $452 USD

  🟢 Apr 1-7:   $320 (cheap)
  🔴 Apr 8-14:  $480 (expensive — Nyepi week)
  🟡 Apr 15-21: $350 (moderate)
  🟢 Apr 22-30: $310 (cheap — best window)

DEMAND SIGNALS
  🔴 Bali Spirit Festival (Apr 15-19) — hotel prices spike in Ubud
  🔴 Ubud Food Festival (Apr 22-26) — peak demand
  🟡 Indian school holidays (Apr 1-15) — higher demand from India

BOOKING RECOMMENDATIONS
  ✅ FLIGHTS: Book now — 6-week sweet spot, prices trending up
  ⚠️ HOTELS: Book now for festival periods, wait for non-festival dates

BEST DATES: April 1-14 (before festivals)
AVOID: April 15-26 (overlapping festivals, +40% prices)
SAVINGS: 15-20% vs last-minute booking
SOURCES: 7 verified references with URLs
```

## Project Structure

```
tripagent/
├── core_events.py                 # Event system for live agent progress tracking
├── search/
│   └── web_search.py              # Tavily API wrapper (search + batch search)
├── skills/
│   ├── base.py                    # BaseSkill, SkillManifest, SkillResult
│   ├── registry.py                # Skill discovery and loading
│   ├── skill_orchestrator.py      # LLM-powered router (intent → skill plan)
│   ├── flight_search/skill.py     # ✈️ Flight search and comparison
│   ├── hotel_search/skill.py      # 🏨 Hotel search and comparison
│   ├── best_time_to_book/skill.py # ⏰ Booking timing prediction
│   ├── itinerary_planner/skill.py # 📋 Day-by-day itinerary builder
│   ├── destination_intel/skill.py # 🌍 Visa, weather, festivals, tips
│   └── trip_compare/skill.py      # 🆚 Side-by-side destination comparison
├── ui/
│   └── chat_app.py                # Streamlit chat interface with live agent view
├── tests/
├── .env.example
├── pyproject.toml
└── README.md
```

## Adding a New Skill

The architecture is designed for extensibility. To add a new skill:

1. Create `skills/your_skill/skill.py`
2. Define a `SkillManifest` (name, description, triggers, inputs)
3. Extend `BaseSkill` and implement `execute(params) → SkillResult`
4. Register in `skills/registry.py`

The orchestrator automatically discovers and routes to it. No changes to the UI needed.

```python
# Example: Adding a "price_tracker" skill
class PriceTrackerSkill(BaseSkill):
    manifest = SkillManifest(
        name="price_tracker",
        description="Monitor flight prices and alert on drops",
        triggers=["track price", "alert me", "price drop"],
        inputs_required=["origin", "destination"],
    )

    def execute(self, params: dict) -> SkillResult:
        # Use self.web_search() and self.emit() from BaseSkill
        results = self.web_search(f"flights {params['origin']} to {params['destination']} prices")
        # ... analyze and return SkillResult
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
pip install anthropic tavily-python streamlit plotly pydantic python-dotenv
```

### 3. Set up API keys

```bash
cp .env.example .env
```

Edit `.env`:
```
ANTHROPIC_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
```

- Anthropic API key: [console.anthropic.com](https://console.anthropic.com)
- Tavily API key: [tavily.com](https://tavily.com) (free: 1,000 searches/month)

### 4. Run

```bash
streamlit run ui/chat_app.py
```

Then open http://localhost:8501 and start chatting.

## Tech Stack

| Component | Tool | Why |
|-----------|------|-----|
| LLM | Claude (Anthropic) | Best for agentic reasoning and structured output |
| Web Search | Tavily API | Structured search results, no scraping |
| UI | Streamlit | Fast prototyping with chat support |
| Schemas | Pydantic (dataclasses) | Structured skill manifests and results |
| Language | Python 3.11+ | Core language |

## Design Decisions

- **Skill architecture over monolithic agents** — Each skill is self-contained with its own search queries, analysis prompts, and output format. Adding a new capability doesn't touch existing code.
- **LLM-powered routing** — The orchestrator uses Claude to classify intent and extract parameters, not regex or keyword matching. Handles natural language ambiguity.
- **Web search over APIs** — No dependency on specific airline/hotel APIs. Works for any destination worldwide. Prices are always current.
- **Event streaming** — Skills emit search/progress events in real-time, making the agentic orchestration visible to the user instead of a black box.
- **Source attribution** — Every price and recommendation traces back to a URL. Follows Explainable AI principles.

## Roadmap

- [ ] Price Drop Watchdog — monitor prices over time and alert on drops
- [ ] "What If" Scenario Engine — shift dates, change budget, compare options
- [ ] Eval framework — score itinerary quality, price accuracy, source reliability
- [ ] Multi-city trip planning — combine multiple destinations
- [ ] Group trip splitter — handle different budgets and interests

## License

MIT

---

Built by [Divyansh Pandey](https://www.linkedin.com/in/divyansh-pandey-bb125a187/)

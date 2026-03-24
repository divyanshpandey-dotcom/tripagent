from pydantic import BaseModel


class TripQuery(BaseModel):
    origin: str
    destination: str
    travel_month: str
    travel_year: int = 2026
    budget: float | None = None
    trip_duration_days: int | None = None


class PriceDateRange(BaseModel):
    date_range: str
    avg_price: str
    label: str  # "cheap", "moderate", "expensive"


class PriceSnapshot(BaseModel):
    current_avg_flight: str
    cheapest_dates: list[str]
    most_expensive_dates: list[str]
    price_range: str
    price_by_period: list[PriceDateRange]
    sources: list[str]


class DemandSignal(BaseModel):
    event: str
    date: str
    impact: str
    severity: str  # "high", "medium", "low"


class BookingRecommendation(BaseModel):
    category: str  # "flights" or "hotels"
    action: str
    reason: str
    confidence: str  # "high", "medium", "low"


class BookingLink(BaseModel):
    platform: str  # "Skyscanner", "Google Flights", "MakeMyTrip", etc.
    url: str
    price: str
    label: str  # "cheapest", "best value", "flexible"


class PredictionResult(BaseModel):
    route: str
    travel_month: str
    price_snapshot: PriceSnapshot
    demand_signals: list[DemandSignal]
    booking_recommendations: list[BookingRecommendation]
    booking_links: list[BookingLink] = []
    best_travel_dates: str
    avoid_dates: str
    estimated_savings: str
    summary: str
    sources: list[str]

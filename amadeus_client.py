"""Amadeus API wrapper for the Flight Price Tracker."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional
from amadeus import Client, ResponseError
from config import AMADEUS_API_KEY, AMADEUS_API_SECRET, DEFAULT_CURRENCY


@dataclass
class FlightOffer:
    """Represents a flight offer from Amadeus."""

    price: Decimal
    currency: str
    stops: int
    duration_minutes: int
    airline: str
    departure_date: date


def get_client() -> Client:
    """Create and return an Amadeus client."""
    if not AMADEUS_API_KEY or not AMADEUS_API_SECRET:
        raise ValueError("AMADEUS_API_KEY and AMADEUS_API_SECRET must be set")
    return Client(client_id=AMADEUS_API_KEY, client_secret=AMADEUS_API_SECRET)


def parse_duration(duration_str: str) -> int:
    """Parse ISO 8601 duration string (e.g., 'PT2H30M') to minutes."""
    # Remove 'PT' prefix
    duration_str = duration_str.replace("PT", "")

    hours = 0
    minutes = 0

    if "H" in duration_str:
        hours_part, duration_str = duration_str.split("H")
        hours = int(hours_part)

    if "M" in duration_str:
        minutes_part = duration_str.replace("M", "")
        if minutes_part:
            minutes = int(minutes_part)

    return hours * 60 + minutes


def search_flights(
    client: Client,
    origin: str,
    destination: str,
    departure_date: date,
    max_stops: Optional[int] = None,
    max_duration_hours: Optional[int] = None,
    currency: str = DEFAULT_CURRENCY,
    max_results: int = 10,
) -> list[FlightOffer]:
    """
    Search for flight offers.

    Args:
        client: Amadeus client
        origin: Origin airport IATA code
        destination: Destination airport IATA code
        departure_date: Date of departure
        max_stops: Maximum number of stops (None for any)
        max_duration_hours: Maximum flight duration in hours (None for any)
        currency: Currency code for prices
        max_results: Maximum number of results to return

    Returns:
        List of FlightOffer objects sorted by price
    """
    try:
        response = client.shopping.flight_offers_search.get(
            originLocationCode=origin,
            destinationLocationCode=destination,
            departureDate=departure_date.isoformat(),
            adults=1,
            currencyCode=currency,
            max=max_results,
        )
    except ResponseError as e:
        print(f"Amadeus API error: {e}")
        return []

    offers = []
    for offer in response.data:
        # Calculate total stops across all segments
        itineraries = offer.get("itineraries", [])
        if not itineraries:
            continue

        # We only care about outbound itinerary
        outbound = itineraries[0]
        segments = outbound.get("segments", [])
        stops = len(segments) - 1  # Number of stops = segments - 1

        # Parse duration
        duration_str = outbound.get("duration", "PT0H0M")
        duration_minutes = parse_duration(duration_str)

        # Get price
        price_info = offer.get("price", {})
        price = Decimal(price_info.get("total", "0"))
        currency_code = price_info.get("currency", currency)

        # Get operating airline (from first segment)
        airline = segments[0].get("carrierCode", "Unknown") if segments else "Unknown"

        # Apply filters
        if max_stops is not None and stops > max_stops:
            continue
        if max_duration_hours is not None and duration_minutes > max_duration_hours * 60:
            continue

        offers.append(
            FlightOffer(
                price=price,
                currency=currency_code,
                stops=stops,
                duration_minutes=duration_minutes,
                airline=airline,
                departure_date=departure_date,
            )
        )

    # Sort by price
    offers.sort(key=lambda x: x.price)
    return offers


def get_cheapest_offer(
    client: Client,
    origin: str,
    destination: str,
    departure_date: date,
    max_stops: Optional[int] = None,
    max_duration_hours: Optional[int] = None,
) -> Optional[FlightOffer]:
    """Get the cheapest flight offer for a given route and date."""
    offers = search_flights(
        client,
        origin,
        destination,
        departure_date,
        max_stops=max_stops,
        max_duration_hours=max_duration_hours,
        max_results=5,
    )
    return offers[0] if offers else None

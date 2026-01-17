"""Supabase database operations for the Flight Price Tracker."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY


def get_client() -> Client:
    """Create and return a Supabase client."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")
    return create_client(SUPABASE_URL, SUPABASE_KEY)


# City Pairs Operations

def get_all_city_pairs(client: Client) -> list[dict]:
    """Get all city pairs."""
    response = client.table("city_pairs").select("*").order("created_at").execute()
    return response.data


def get_active_city_pairs(client: Client) -> list[dict]:
    """Get only active city pairs."""
    response = (
        client.table("city_pairs")
        .select("*")
        .eq("is_active", True)
        .order("created_at")
        .execute()
    )
    return response.data


def add_city_pair(
    client: Client, origin: str, destination: str, is_active: bool = True
) -> dict:
    """Add a new city pair."""
    response = (
        client.table("city_pairs")
        .insert({"origin": origin, "destination": destination, "is_active": is_active})
        .execute()
    )
    return response.data[0] if response.data else None


def update_city_pair_status(client: Client, city_pair_id: str, is_active: bool) -> dict:
    """Update the active status of a city pair."""
    response = (
        client.table("city_pairs")
        .update({"is_active": is_active})
        .eq("id", city_pair_id)
        .execute()
    )
    return response.data[0] if response.data else None


def delete_city_pair(client: Client, city_pair_id: str) -> bool:
    """Delete a city pair and its associated data."""
    # Delete associated search filters first
    client.table("search_filters").delete().eq("city_pair_id", city_pair_id).execute()
    # Delete associated price history
    client.table("price_history").delete().eq("city_pair_id", city_pair_id).execute()
    # Delete the city pair
    client.table("city_pairs").delete().eq("id", city_pair_id).execute()
    return True


# Search Filters Operations

def get_search_filter(client: Client, city_pair_id: str) -> Optional[dict]:
    """Get search filter for a city pair."""
    response = (
        client.table("search_filters")
        .select("*")
        .eq("city_pair_id", city_pair_id)
        .execute()
    )
    return response.data[0] if response.data else None


def upsert_search_filter(
    client: Client,
    city_pair_id: str,
    max_stops: Optional[int] = None,
    max_duration_hours: Optional[int] = None,
    travel_date_start: Optional[date] = None,
    travel_date_end: Optional[date] = None,
) -> dict:
    """Create or update search filter for a city pair."""
    data = {
        "city_pair_id": city_pair_id,
        "max_stops": max_stops,
        "max_duration_hours": max_duration_hours,
        "travel_date_start": travel_date_start.isoformat() if travel_date_start else None,
        "travel_date_end": travel_date_end.isoformat() if travel_date_end else None,
    }

    existing = get_search_filter(client, city_pair_id)
    if existing:
        response = (
            client.table("search_filters")
            .update(data)
            .eq("id", existing["id"])
            .execute()
        )
    else:
        response = client.table("search_filters").insert(data).execute()

    return response.data[0] if response.data else None


# Price History Operations

def add_price_record(
    client: Client,
    city_pair_id: str,
    travel_date: date,
    price: Decimal,
    currency: str,
    stops: int,
    duration_minutes: int,
    airline: str,
) -> dict:
    """Add a new price record."""
    response = (
        client.table("price_history")
        .insert({
            "city_pair_id": city_pair_id,
            "travel_date": travel_date.isoformat(),
            "price": float(price),
            "currency": currency,
            "stops": stops,
            "duration_minutes": duration_minutes,
            "airline": airline,
            "collected_at": datetime.utcnow().isoformat(),
        })
        .execute()
    )
    return response.data[0] if response.data else None


def get_price_history(
    client: Client,
    city_pair_id: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = 1000,
) -> list[dict]:
    """Get price history with optional filters."""
    query = client.table("price_history").select("*, city_pairs(*)")

    if city_pair_id:
        query = query.eq("city_pair_id", city_pair_id)
    if start_date:
        query = query.gte("travel_date", start_date.isoformat())
    if end_date:
        query = query.lte("travel_date", end_date.isoformat())

    response = query.order("collected_at", desc=True).limit(limit).execute()
    return response.data


def get_lowest_prices(
    client: Client,
    city_pair_id: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    """Get lowest prices grouped by city pair and travel date."""
    query = client.table("price_history").select("*, city_pairs(*)")

    if city_pair_id:
        query = query.eq("city_pair_id", city_pair_id)

    response = query.order("price").limit(limit).execute()
    return response.data


def get_price_stats(client: Client, city_pair_id: str) -> dict:
    """Get price statistics for a city pair."""
    response = (
        client.table("price_history")
        .select("price")
        .eq("city_pair_id", city_pair_id)
        .execute()
    )

    if not response.data:
        return {"min": None, "max": None, "avg": None, "count": 0}

    prices = [r["price"] for r in response.data]
    return {
        "min": min(prices),
        "max": max(prices),
        "avg": sum(prices) / len(prices),
        "count": len(prices),
    }


def get_city_pairs_with_filters(client: Client) -> list[dict]:
    """Get all city pairs with their search filters."""
    response = (
        client.table("city_pairs")
        .select("*, search_filters(*)")
        .eq("is_active", True)
        .execute()
    )
    return response.data

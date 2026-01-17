"""Price collection script for the Flight Price Tracker.

This script is designed to be run by GitHub Actions on a schedule.
It fetches active city pairs from Supabase, queries Amadeus for prices,
and stores the results back in Supabase.
"""

import sys
from datetime import date, timedelta
from typing import Optional

import db
import amadeus_client
from config import DEFAULT_SEARCH_DAYS_AHEAD


def collect_prices_for_pair(
    amadeus: amadeus_client.Client,
    supabase: db.Client,
    city_pair: dict,
    search_filter: Optional[dict],
) -> int:
    """
    Collect prices for a single city pair.

    Returns the number of prices collected.
    """
    origin = city_pair["origin"]
    destination = city_pair["destination"]
    city_pair_id = city_pair["id"]

    # Determine date range
    today = date.today()
    if search_filter:
        start_date = (
            date.fromisoformat(search_filter["travel_date_start"])
            if search_filter.get("travel_date_start")
            else today + timedelta(days=1)
        )
        end_date = (
            date.fromisoformat(search_filter["travel_date_end"])
            if search_filter.get("travel_date_end")
            else today + timedelta(days=DEFAULT_SEARCH_DAYS_AHEAD)
        )
        max_stops = search_filter.get("max_stops")
        max_duration = search_filter.get("max_duration_hours")
    else:
        start_date = today + timedelta(days=1)
        end_date = today + timedelta(days=DEFAULT_SEARCH_DAYS_AHEAD)
        max_stops = None
        max_duration = None

    # Ensure start_date is in the future
    if start_date <= today:
        start_date = today + timedelta(days=1)

    # Ensure end_date is after start_date
    if end_date <= start_date:
        end_date = start_date + timedelta(days=30)

    collected = 0

    # Sample dates throughout the range (to conserve API calls)
    # Check every 7 days within the range
    current_date = start_date
    while current_date <= end_date:
        print(f"  Checking {origin} -> {destination} on {current_date}...")

        offer = amadeus_client.get_cheapest_offer(
            amadeus,
            origin,
            destination,
            current_date,
            max_stops=max_stops,
            max_duration_hours=max_duration,
        )

        if offer:
            db.add_price_record(
                supabase,
                city_pair_id=city_pair_id,
                travel_date=offer.departure_date,
                price=offer.price,
                currency=offer.currency,
                stops=offer.stops,
                duration_minutes=offer.duration_minutes,
                airline=offer.airline,
            )
            print(f"    Found: ${offer.price} ({offer.airline}, {offer.stops} stops)")
            collected += 1
        else:
            print(f"    No offers found")

        # Move to next sample date (every 7 days)
        current_date += timedelta(days=7)

    return collected


def main():
    """Main entry point for the price collector."""
    print("=" * 60)
    print("Flight Price Tracker - Price Collection")
    print("=" * 60)

    # Initialize clients
    try:
        supabase = db.get_client()
        amadeus = amadeus_client.get_client()
    except ValueError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)

    # Get active city pairs with their filters
    city_pairs = db.get_city_pairs_with_filters(supabase)

    if not city_pairs:
        print("No active city pairs found. Add some via the dashboard.")
        return

    print(f"Found {len(city_pairs)} active city pair(s)")
    print("-" * 60)

    total_collected = 0
    for pair in city_pairs:
        origin = pair["origin"]
        destination = pair["destination"]
        print(f"\nProcessing: {origin} -> {destination}")

        # Get the search filter (if any)
        filters = pair.get("search_filters", [])
        search_filter = filters[0] if filters else None

        try:
            collected = collect_prices_for_pair(amadeus, supabase, pair, search_filter)
            total_collected += collected
        except Exception as e:
            print(f"  Error: {e}")
            continue

    print("\n" + "=" * 60)
    print(f"Collection complete. {total_collected} price(s) recorded.")
    print("=" * 60)


if __name__ == "__main__":
    main()

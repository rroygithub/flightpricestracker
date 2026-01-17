"""Streamlit dashboard for the Flight Price Tracker."""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta

import db
from config import (
    ALL_AIRPORTS,
    MAX_STOPS_OPTIONS,
    DEFAULT_SEARCH_DAYS_AHEAD,
    get_airport_display_name,
)

st.set_page_config(
    page_title="Flight Price Tracker",
    page_icon="✈️",
    layout="wide",
)


@st.cache_resource
def get_supabase_client():
    """Get a cached Supabase client."""
    return db.get_client()


def main():
    st.title("✈️ Flight Price Tracker")

    # Sidebar navigation
    page = st.sidebar.radio(
        "Navigation",
        ["Monitor Setup", "Price History", "Lowest Prices"],
    )

    try:
        client = get_supabase_client()
    except ValueError as e:
        st.error(f"Database connection error: {e}")
        st.info("Please configure your Supabase credentials in .env file.")
        return

    if page == "Monitor Setup":
        render_monitor_setup(client)
    elif page == "Price History":
        render_price_history(client)
    elif page == "Lowest Prices":
        render_lowest_prices(client)


def render_monitor_setup(client):
    """Render the Monitor Setup page."""
    st.header("Monitor Setup")
    st.write("Add city pairs to monitor and configure search filters.")

    # Add new city pair section
    st.subheader("Add New City Pair")

    col1, col2, col3 = st.columns([2, 2, 1])

    airport_options = {f"{code} - {name}": code for code, name in ALL_AIRPORTS.items()}

    with col1:
        origin_display = st.selectbox(
            "Origin Airport",
            options=sorted(airport_options.keys()),
            key="new_origin",
        )
    with col2:
        destination_display = st.selectbox(
            "Destination Airport",
            options=sorted(airport_options.keys()),
            key="new_destination",
        )
    with col3:
        st.write("")  # Spacer
        st.write("")  # Spacer
        if st.button("Add City Pair", type="primary"):
            origin = airport_options[origin_display]
            destination = airport_options[destination_display]

            if origin == destination:
                st.error("Origin and destination must be different.")
            else:
                db.add_city_pair(client, origin, destination)
                st.success(f"Added {origin} → {destination}")
                st.rerun()

    st.divider()

    # Display existing city pairs
    st.subheader("Monitored City Pairs")

    city_pairs = db.get_all_city_pairs(client)

    if not city_pairs:
        st.info("No city pairs configured yet. Add one above to get started.")
        return

    for pair in city_pairs:
        pair_id = pair["id"]
        origin = pair["origin"]
        destination = pair["destination"]
        is_active = pair["is_active"]

        with st.expander(
            f"{'🟢' if is_active else '🔴'} {origin} → {destination}",
            expanded=False,
        ):
            col1, col2, col3 = st.columns([1, 1, 1])

            with col1:
                # Toggle active status
                new_status = st.checkbox(
                    "Active",
                    value=is_active,
                    key=f"active_{pair_id}",
                )
                if new_status != is_active:
                    db.update_city_pair_status(client, pair_id, new_status)
                    st.rerun()

            with col3:
                if st.button("Delete", key=f"delete_{pair_id}", type="secondary"):
                    db.delete_city_pair(client, pair_id)
                    st.success(f"Deleted {origin} → {destination}")
                    st.rerun()

            # Search filter settings
            st.write("**Search Filters**")

            existing_filter = db.get_search_filter(client, pair_id)

            filter_col1, filter_col2 = st.columns(2)

            with filter_col1:
                # Max stops
                stops_options = {label: value for value, label in MAX_STOPS_OPTIONS}
                current_stops = existing_filter.get("max_stops") if existing_filter else None
                current_stops_label = next(
                    (label for value, label in MAX_STOPS_OPTIONS if value == current_stops),
                    "Any",
                )
                selected_stops_label = st.selectbox(
                    "Max Stops",
                    options=list(stops_options.keys()),
                    index=list(stops_options.keys()).index(current_stops_label),
                    key=f"stops_{pair_id}",
                )
                selected_stops = stops_options[selected_stops_label]

                # Max duration
                current_duration = (
                    existing_filter.get("max_duration_hours") if existing_filter else None
                )
                max_duration = st.number_input(
                    "Max Duration (hours)",
                    min_value=0,
                    max_value=48,
                    value=current_duration or 0,
                    help="0 = no limit",
                    key=f"duration_{pair_id}",
                )
                max_duration = max_duration if max_duration > 0 else None

            with filter_col2:
                # Travel date range
                today = date.today()
                default_start = today + timedelta(days=1)
                default_end = today + timedelta(days=DEFAULT_SEARCH_DAYS_AHEAD)

                current_start = (
                    date.fromisoformat(existing_filter["travel_date_start"])
                    if existing_filter and existing_filter.get("travel_date_start")
                    else default_start
                )
                current_end = (
                    date.fromisoformat(existing_filter["travel_date_end"])
                    if existing_filter and existing_filter.get("travel_date_end")
                    else default_end
                )

                travel_start = st.date_input(
                    "Travel Date Start",
                    value=current_start,
                    min_value=today,
                    key=f"start_{pair_id}",
                )
                travel_end = st.date_input(
                    "Travel Date End",
                    value=current_end,
                    min_value=travel_start,
                    key=f"end_{pair_id}",
                )

            if st.button("Save Filters", key=f"save_{pair_id}"):
                db.upsert_search_filter(
                    client,
                    pair_id,
                    max_stops=selected_stops,
                    max_duration_hours=max_duration,
                    travel_date_start=travel_start,
                    travel_date_end=travel_end,
                )
                st.success("Filters saved!")


def render_price_history(client):
    """Render the Price History page."""
    st.header("Price History")
    st.write("View price trends over time for monitored city pairs.")

    city_pairs = db.get_all_city_pairs(client)

    if not city_pairs:
        st.info("No city pairs configured. Go to Monitor Setup to add some.")
        return

    # City pair selector
    pair_options = {
        f"{p['origin']} → {p['destination']}": p["id"] for p in city_pairs
    }

    selected_pairs = st.multiselect(
        "Select City Pairs",
        options=list(pair_options.keys()),
        default=list(pair_options.keys())[:3] if len(pair_options) >= 3 else list(pair_options.keys()),
    )

    if not selected_pairs:
        st.info("Select at least one city pair to view price history.")
        return

    # Date range filter
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input(
            "From Date",
            value=date.today() - timedelta(days=30),
        )
    with col2:
        end_date = st.date_input(
            "To Date",
            value=date.today() + timedelta(days=90),
        )

    # Fetch and display data
    all_data = []
    for pair_display in selected_pairs:
        pair_id = pair_options[pair_display]
        prices = db.get_price_history(
            client,
            city_pair_id=pair_id,
            start_date=start_date,
            end_date=end_date,
        )
        for p in prices:
            all_data.append({
                "Route": pair_display,
                "Travel Date": p["travel_date"],
                "Price": p["price"],
                "Collected At": p["collected_at"],
                "Airline": p["airline"],
                "Stops": p["stops"],
            })

    if not all_data:
        st.info("No price data available for the selected criteria.")
        return

    df = pd.DataFrame(all_data)
    df["Travel Date"] = pd.to_datetime(df["Travel Date"])
    df["Collected At"] = pd.to_datetime(df["Collected At"])

    # Price trend chart
    st.subheader("Price Trends by Travel Date")

    fig = px.line(
        df,
        x="Travel Date",
        y="Price",
        color="Route",
        markers=True,
        title="Lowest Prices Over Time",
    )
    fig.update_layout(
        xaxis_title="Travel Date",
        yaxis_title="Price (USD)",
        legend_title="Route",
    )
    st.plotly_chart(fig, use_container_width=True)

    # Collection timeline
    st.subheader("Price Collection Timeline")

    fig2 = px.scatter(
        df,
        x="Collected At",
        y="Price",
        color="Route",
        size="Stops",
        hover_data=["Airline", "Travel Date"],
        title="Prices by Collection Time",
    )
    fig2.update_layout(
        xaxis_title="Collection Time",
        yaxis_title="Price (USD)",
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Statistics
    st.subheader("Statistics")

    for pair_display in selected_pairs:
        pair_id = pair_options[pair_display]
        stats = db.get_price_stats(client, pair_id)

        if stats["count"] > 0:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric(f"{pair_display} - Min", f"${stats['min']:.2f}")
            with col2:
                st.metric("Max", f"${stats['max']:.2f}")
            with col3:
                st.metric("Avg", f"${stats['avg']:.2f}")
            with col4:
                st.metric("Samples", stats["count"])


def render_lowest_prices(client):
    """Render the Lowest Prices page."""
    st.header("Lowest Prices")
    st.write("View the best prices found across all monitored routes.")

    city_pairs = db.get_all_city_pairs(client)

    if not city_pairs:
        st.info("No city pairs configured. Go to Monitor Setup to add some.")
        return

    # Optional filter by city pair
    pair_options = {"All Routes": None}
    pair_options.update(
        {f"{p['origin']} → {p['destination']}": p["id"] for p in city_pairs}
    )

    selected_pair = st.selectbox(
        "Filter by Route",
        options=list(pair_options.keys()),
    )

    pair_id = pair_options[selected_pair]

    # Get lowest prices
    prices = db.get_lowest_prices(client, city_pair_id=pair_id, limit=100)

    if not prices:
        st.info("No price data available yet. Run the collector to fetch prices.")
        return

    # Convert to DataFrame
    data = []
    for p in prices:
        city_pair = p.get("city_pairs", {})
        data.append({
            "Route": f"{city_pair.get('origin', '?')} → {city_pair.get('destination', '?')}",
            "Travel Date": p["travel_date"],
            "Price": f"${p['price']:.2f}",
            "Price_num": p["price"],
            "Airline": p["airline"],
            "Stops": p["stops"],
            "Duration": f"{p['duration_minutes'] // 60}h {p['duration_minutes'] % 60}m",
            "Collected": p["collected_at"][:10],
        })

    df = pd.DataFrame(data)

    # Highlight lowest prices
    st.dataframe(
        df[["Route", "Travel Date", "Price", "Airline", "Stops", "Duration", "Collected"]],
        use_container_width=True,
        hide_index=True,
    )

    # Best deals section
    st.subheader("Best Deals by Route")

    for pair in city_pairs:
        pair_id = pair["id"]
        route = f"{pair['origin']} → {pair['destination']}"

        route_prices = [p for p in prices if p.get("city_pairs", {}).get("id") == pair_id]
        if route_prices:
            best = min(route_prices, key=lambda x: x["price"])
            col1, col2, col3 = st.columns([2, 1, 1])
            with col1:
                st.write(f"**{route}**")
            with col2:
                st.write(f"${best['price']:.2f}")
            with col3:
                st.write(f"on {best['travel_date']}")


if __name__ == "__main__":
    main()

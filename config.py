"""Configuration and constants for the Flight Price Tracker."""

import os
from dotenv import load_dotenv

load_dotenv()

# API Configuration
AMADEUS_API_KEY = os.getenv("AMADEUS_API_KEY")
AMADEUS_API_SECRET = os.getenv("AMADEUS_API_SECRET")

# Supabase Configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Default currency
DEFAULT_CURRENCY = "USD"

# Collection settings
DEFAULT_SEARCH_DAYS_AHEAD = 90  # Search for flights up to 90 days out
MAX_STOPS_OPTIONS = [
    (None, "Any"),
    (0, "Direct only"),
    (1, "1 stop max"),
    (2, "2 stops max"),
]

# Major US Airports
US_AIRPORTS = {
    "ATL": "Atlanta (Hartsfield-Jackson)",
    "LAX": "Los Angeles (LAX)",
    "ORD": "Chicago (O'Hare)",
    "DFW": "Dallas/Fort Worth",
    "DEN": "Denver",
    "JFK": "New York (JFK)",
    "SFO": "San Francisco",
    "SEA": "Seattle-Tacoma",
    "LAS": "Las Vegas",
    "MCO": "Orlando",
    "EWR": "Newark",
    "MIA": "Miami",
    "PHX": "Phoenix",
    "IAH": "Houston (George Bush)",
    "BOS": "Boston (Logan)",
    "MSP": "Minneapolis-St. Paul",
    "DTW": "Detroit",
    "PHL": "Philadelphia",
    "LGA": "New York (LaGuardia)",
    "BWI": "Baltimore/Washington",
    "SLC": "Salt Lake City",
    "DCA": "Washington (Reagan)",
    "IAD": "Washington (Dulles)",
    "SAN": "San Diego",
    "TPA": "Tampa",
    "AUS": "Austin",
    "HNL": "Honolulu",
}

# Major International Airports
INTERNATIONAL_AIRPORTS = {
    "LHR": "London (Heathrow)",
    "CDG": "Paris (Charles de Gaulle)",
    "FRA": "Frankfurt",
    "AMS": "Amsterdam (Schiphol)",
    "MAD": "Madrid",
    "BCN": "Barcelona",
    "FCO": "Rome (Fiumicino)",
    "MUC": "Munich",
    "ZRH": "Zurich",
    "DUB": "Dublin",
    "LIS": "Lisbon",
    "NRT": "Tokyo (Narita)",
    "HND": "Tokyo (Haneda)",
    "ICN": "Seoul (Incheon)",
    "SIN": "Singapore (Changi)",
    "HKG": "Hong Kong",
    "BKK": "Bangkok (Suvarnabhumi)",
    "SYD": "Sydney",
    "MEL": "Melbourne",
    "AKL": "Auckland",
    "DEL": "New Delhi",
    "BOM": "Mumbai",
    "DXB": "Dubai",
    "DOH": "Doha",
    "MEX": "Mexico City",
    "GRU": "São Paulo (Guarulhos)",
    "EZE": "Buenos Aires (Ezeiza)",
    "YYZ": "Toronto (Pearson)",
    "YVR": "Vancouver",
    "CUN": "Cancún",
}

# Combined airport list for dropdowns
ALL_AIRPORTS = {**US_AIRPORTS, **INTERNATIONAL_AIRPORTS}


def get_airport_display_name(code: str) -> str:
    """Get display name for an airport code."""
    return ALL_AIRPORTS.get(code, code)


def get_airport_choices() -> list[tuple[str, str]]:
    """Get list of airport choices for dropdowns."""
    return [(code, f"{code} - {name}") for code, name in sorted(ALL_AIRPORTS.items())]

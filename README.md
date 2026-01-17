# Flight Price Tracker

A Python application that collects and displays historical airfare data using the Amadeus API, Supabase for storage, and Streamlit for the dashboard.

## Features

- **Monitor city pairs**: Track flight prices between any combination of 50+ major airports
- **Configurable filters**: Set max stops, duration limits, and travel date ranges
- **Automated collection**: GitHub Actions collects prices 4x daily
- **Interactive dashboard**: View price trends, charts, and find the best deals

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  GitHub Actions │────▶│  Amadeus API    │────▶│    Supabase     │
│  (4x daily)     │     │  Flight Search  │     │   PostgreSQL    │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
                                                ┌─────────────────┐
                                                │   Streamlit     │
                                                │   Dashboard     │
                                                └─────────────────┘
```

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/rroygithub/flightpricestracker.git
cd flightpricestracker
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up Supabase

1. Create a project at [supabase.com](https://supabase.com/)
2. Run this SQL in the SQL Editor:

```sql
-- City pairs table
CREATE TABLE city_pairs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    origin VARCHAR(3) NOT NULL,
    destination VARCHAR(3) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Search filters table
CREATE TABLE search_filters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    city_pair_id UUID REFERENCES city_pairs(id) ON DELETE CASCADE,
    max_stops INTEGER,
    max_duration_hours INTEGER,
    travel_date_start DATE,
    travel_date_end DATE
);

-- Price history table
CREATE TABLE price_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    city_pair_id UUID REFERENCES city_pairs(id) ON DELETE CASCADE,
    travel_date DATE NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    stops INTEGER,
    duration_minutes INTEGER,
    airline VARCHAR(50),
    collected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for faster queries
CREATE INDEX idx_price_history_city_pair ON price_history(city_pair_id);
CREATE INDEX idx_price_history_travel_date ON price_history(travel_date);
```

### 4. Set up Amadeus API

1. Register at [developers.amadeus.com](https://developers.amadeus.com/)
2. Create an app to get your API key and secret

### 5. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```
AMADEUS_API_KEY=your_key
AMADEUS_API_SECRET=your_secret
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_anon_key
```

### 6. Run the dashboard

```bash
streamlit run app.py
```

### 7. Configure GitHub Actions (for automated collection)

Add these secrets to your repository (Settings → Secrets → Actions):

- `AMADEUS_API_KEY`
- `AMADEUS_API_SECRET`
- `SUPABASE_URL`
- `SUPABASE_KEY`

The workflow runs automatically at 00:00, 06:00, 12:00, and 18:00 UTC.

## Usage

### Adding City Pairs

1. Open the Streamlit dashboard
2. Go to "Monitor Setup"
3. Select origin and destination airports
4. Click "Add City Pair"
5. Configure filters (optional): max stops, duration, date range

### Viewing Price History

- Go to "Price History" to see price trends over time
- Select multiple routes to compare on the same chart
- View statistics: min, max, average prices

### Finding Best Deals

- Go to "Lowest Prices" for a sorted list of the cheapest flights found
- Filter by route to focus on specific city pairs

## API Budget

- Amadeus free tier: 2,000 calls/month
- 4 collections/day × 30 days = ~120 calls/city pair/month
- Maximum ~15-16 city pairs with free tier

## Project Structure

```
flightpricestracker/
├── app.py                    # Streamlit dashboard
├── collector.py              # Price collection script
├── db.py                     # Supabase database operations
├── amadeus_client.py         # Amadeus API wrapper
├── config.py                 # Configuration and constants
├── requirements.txt          # Python dependencies
├── .env.example              # Environment template
└── .github/
    └── workflows/
        └── collect_prices.yml  # GitHub Actions workflow
```

## License

MIT

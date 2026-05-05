# CS498 - Stage 3 Prototype (MongoDB + Airbnb)

Implements the Stage 2 design on MongoDB Atlas, with all six required queries
and a basic Streamlit frontend.

## Layout

| File | Purpose |
|------|---------|
| `load_all_cities.py` | ETL: cleans CSVs and loads listings/reviews/neighborhoods (subset per city) |
| `create_indexes.py` | Creates the indexes from Stage 2 |
| `test_connection.py` | Verifies the Atlas connection |
| `check_counts.py` | Sanity check of collection counts |
| `queries.py` | All six Stage 2 queries (Q1-Q6) |
| `run_all_queries.py` | Runs Q1-Q6 from the terminal |
| `app.py` | Streamlit frontend with one screen per query |
| `.env` | Holds `MONGODB_URI` (not committed) |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` with:

```
MONGODB_URI=<your Atlas connection string>
```

## Load and index data (one time)

```bash
python load_all_cities.py
python create_indexes.py
python check_counts.py
```

## Run all queries from the CLI

```bash
python run_all_queries.py
```

## Run the frontend

```bash
streamlit run app.py
```

Open the URL Streamlit prints (default `http://localhost:8501`).

## Query mapping (Stage 2 -> code)

| Query | Function |
|-------|----------|
| Q1 - Portland availability over a 2-day window | `queries.query1_portland_available` |
| Q2 - Neighborhoods with no listings for a month | `queries.query2_neighborhoods_no_listings` |
| Q3 - Salem Entire home availability ranges | `queries.query3_salem_availability_ranges` |
| Q4 - Portland Entire home booking trend Mar-Aug | `queries.query4_portland_booking_trend` |
| Q5 - December reviews by city and year | `queries.query5_december_reviews_by_city_year` |
| Q6 - Repeat reviewers with re-availability | `queries.query6_repeat_reviewers_with_availability` |

For the presentation, demoing Q1 and Q5 is enough; all six are still
implemented in code.

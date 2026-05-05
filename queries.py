"""
Stage 3 query implementations for the Stage 2 design.

Each function returns plain Python lists/dicts so they can be reused by
the CLI runner (run_all_queries.py) and the Streamlit frontend (app.py).

Schema reminder (created by load_all_cities.py):
- listings: listing_id, city, name, neighborhood, room_type, property_type,
            accommodates, amenities, price, minimum_nights, maximum_nights,
            review_scores.rating, listing_url, description,
            host.host_id, host.host_name,
            calendar: [{ date, available, price, minimum_nights, maximum_nights }]
- reviews:  review_id, listing_id, city, date, reviewer_id, reviewer_name, comments
- neighborhoods: city, neighborhood

City values used by the loader: "Los Angeles", "Portland", "Salem", "San Diego".
Dates everywhere are stored as ISO strings: "YYYY-MM-DD".
"""

import os
from datetime import datetime

from dotenv import load_dotenv
from pymongo import MongoClient


load_dotenv()

_client = MongoClient(os.getenv("MONGODB_URI"))
db = _client["airbnb_stage3"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _days_between(d1, d2):
    fmt = "%Y-%m-%d"
    return (datetime.strptime(d2, fmt) - datetime.strptime(d1, fmt)).days


def _find_consecutive_runs(calendar_entries, min_nights):
    """Return list of (start_date, end_date, length) for consecutive available days."""
    cleaned = [c for c in calendar_entries if c.get("date")]
    cleaned.sort(key=lambda c: c["date"])

    runs = []
    run_start = None
    last_date = None

    for c in cleaned:
        if c.get("available"):
            if run_start is None:
                run_start = c["date"]
                last_date = c["date"]
            elif _days_between(last_date, c["date"]) == 1:
                last_date = c["date"]
            else:
                length = _days_between(run_start, last_date) + 1
                if length >= min_nights:
                    runs.append((run_start, last_date, length))
                run_start = c["date"]
                last_date = c["date"]
        else:
            if run_start is not None:
                length = _days_between(run_start, last_date) + 1
                if length >= min_nights:
                    runs.append((run_start, last_date, length))
                run_start = None
                last_date = None

    if run_start is not None:
        length = _days_between(run_start, last_date) + 1
        if length >= min_nights:
            runs.append((run_start, last_date, length))

    return runs


# ---------------------------------------------------------------------------
# Query 1: Portland listings available during a 2-day period.
# ---------------------------------------------------------------------------

def query1_portland_available(start_date, end_date):
    pipeline = [
        {
            "$match": {
                "city": "Portland",
                "calendar": {
                    "$all": [
                        {"$elemMatch": {"date": start_date, "available": True}},
                        {"$elemMatch": {"date": end_date, "available": True}},
                    ]
                },
            }
        },
        {
            "$project": {
                "_id": 0,
                "name": 1,
                "neighborhood": 1,
                "room_type": 1,
                "property_type": 1,
                "accommodates": 1,
                "amenities": 1,
                "price": 1,
                "rating": "$review_scores.rating",
            }
        },
        {"$sort": {"rating": -1}},
    ]
    return list(db.listings.aggregate(pipeline))


# ---------------------------------------------------------------------------
# Query 2: Neighborhoods (in any city) with no listings for a given month.
# ---------------------------------------------------------------------------

def query2_neighborhoods_no_listings(month):
    """month is "YYYY-MM"."""
    have_listings = set()
    pipeline = [
        {"$unwind": "$calendar"},
        {"$match": {"calendar.date": {"$regex": f"^{month}-"}}},
        {
            "$group": {
                "_id": {"city": "$city", "neighborhood": "$neighborhood"}
            }
        },
    ]
    for r in db.listings.aggregate(pipeline):
        have_listings.add((r["_id"]["city"], r["_id"]["neighborhood"]))

    results = []
    for nb in db.neighborhoods.find({}, {"_id": 0, "city": 1, "neighborhood": 1}):
        key = (nb["city"], nb["neighborhood"])
        if key not in have_listings:
            results.append(nb)

    results.sort(key=lambda x: (x["city"], x["neighborhood"]))
    return results


# ---------------------------------------------------------------------------
# Query 3: Salem Entire home/apt availability ranges in a given month
# that satisfy each listing's minimum_nights.
# ---------------------------------------------------------------------------

def query3_salem_availability_ranges(month):
    """month is "YYYY-MM"."""
    cursor = db.listings.find(
        {"city": "Salem", "room_type": "Entire home/apt"},
        {
            "_id": 0,
            "name": 1,
            "minimum_nights": 1,
            "calendar": 1,
        },
    )

    results = []
    for listing in cursor:
        min_nights = listing.get("minimum_nights") or 1
        month_cal = [
            c for c in listing.get("calendar", [])
            if (c.get("date") or "").startswith(f"{month}-")
        ]
        runs = _find_consecutive_runs(month_cal, min_nights)
        for start, end, length in runs:
            results.append(
                {
                    "name": listing.get("name"),
                    "month": month,
                    "from": start,
                    "to": end,
                    "nights_available": length,
                    "minimum_nights": min_nights,
                }
            )
    results.sort(key=lambda r: (r["name"] or "", r["from"]))
    return results


# ---------------------------------------------------------------------------
# Query 4: Portland Entire home/apt booking trend by month (Mar-Aug of a year).
# Sums valid bookable nights using the same consecutive-run logic as Q3.
# ---------------------------------------------------------------------------

def query4_portland_booking_trend(year):
    months = [f"{year}-{str(m).zfill(2)}" for m in range(3, 9)]
    monthly_totals = {m: 0 for m in months}

    cursor = db.listings.find(
        {"city": "Portland", "room_type": "Entire home/apt"},
        {"_id": 0, "minimum_nights": 1, "calendar": 1},
    )

    for listing in cursor:
        min_nights = listing.get("minimum_nights") or 1
        calendar = listing.get("calendar", [])
        for m in months:
            month_cal = [
                c for c in calendar
                if (c.get("date") or "").startswith(f"{m}-")
            ]
            runs = _find_consecutive_runs(month_cal, min_nights)
            monthly_totals[m] += sum(length for _, _, length in runs)

    return [
        {"month": m, "bookable_nights": monthly_totals[m]} for m in months
    ]


# ---------------------------------------------------------------------------
# Query 5: December review counts grouped by city and year.
# ---------------------------------------------------------------------------

def query5_december_reviews_by_city_year():
    pipeline = [
        {"$match": {"date": {"$regex": r"^\d{4}-12-"}}},
        {
            "$group": {
                "_id": {
                    "city": "$city",
                    "year": {"$substr": ["$date", 0, 4]},
                },
                "review_count": {"$sum": 1},
            }
        },
        {"$sort": {"_id.city": 1, "_id.year": 1}},
    ]

    results = []
    for r in db.reviews.aggregate(pipeline):
        results.append(
            {
                "city": r["_id"]["city"],
                "year": r["_id"]["year"],
                "review_count": r["review_count"],
            }
        )
    return results


# ---------------------------------------------------------------------------
# Query 6: Repeat reviewer on the same listing AND the listing was available
# again in the same month as a prior review. Includes other listings by the
# same host in the same city.
# ---------------------------------------------------------------------------

def query6_repeat_reviewers_with_availability():
    pipeline = [
        {
            "$group": {
                "_id": {
                    "listing_id": "$listing_id",
                    "reviewer_id": "$reviewer_id",
                },
                "reviewer_name": {"$first": "$reviewer_name"},
                "dates": {"$push": "$date"},
                "count": {"$sum": 1},
            }
        },
        {"$match": {"count": {"$gte": 2}}},
    ]
    pairs = list(db.reviews.aggregate(pipeline))

    results = []
    for pair in pairs:
        listing_id = pair["_id"]["listing_id"]
        listing = db.listings.find_one({"listing_id": listing_id})
        if not listing:
            continue

        review_dates = sorted(d for d in pair["dates"] if d)
        months_with_reviews = {}
        for d in review_dates:
            month = d[:7]
            months_with_reviews.setdefault(month, d)  # earliest date per month

        calendar = listing.get("calendar", [])
        matched_months = []
        for month, earliest in months_with_reviews.items():
            available_later = [
                c["date"]
                for c in calendar
                if (c.get("date") or "").startswith(f"{month}-")
                and c.get("available")
                and c["date"] > earliest
            ]
            if available_later:
                matched_months.append(month)

        if not matched_months:
            continue

        host = listing.get("host") or {}
        other_listings = list(
            db.listings.find(
                {
                    "host.host_id": host.get("host_id"),
                    "city": listing.get("city"),
                    "listing_id": {"$ne": listing_id},
                },
                {"_id": 0, "name": 1, "listing_url": 1},
            )
        )

        for month in matched_months:
            results.append(
                {
                    "name": listing.get("name"),
                    "url": listing.get("listing_url"),
                    "description": listing.get("description"),
                    "host_name": host.get("host_name"),
                    "reviewer_name": pair.get("reviewer_name"),
                    "month": month,
                    "minimum_nights": listing.get("minimum_nights"),
                    "maximum_nights": listing.get("maximum_nights"),
                    "other_listings_by_host": other_listings,
                }
            )

    results.sort(key=lambda r: (r.get("name") or "", r["month"]))
    return results

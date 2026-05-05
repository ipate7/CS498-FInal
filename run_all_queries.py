"""
CLI runner that executes all 6 Stage 2 queries against MongoDB Atlas.

This is the simplest way to verify the Stage 3 implementation end-to-end
without launching the Streamlit UI.
"""

from pprint import pprint

import queries


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def show(rows, limit=5):
    print(f"Total rows: {len(rows)}")
    if not rows:
        return
    print("First rows:")
    for row in rows[:limit]:
        pprint(row, sort_dicts=False)


def main():
    section("Query 1 - Portland listings available 2024-06-15 and 2024-06-16")
    q1 = queries.query1_portland_available("2024-06-15", "2024-06-16")
    show(q1)

    section("Query 2 - Neighborhoods with no listings in 2024-06")
    q2 = queries.query2_neighborhoods_no_listings("2024-06")
    show(q2)

    section("Query 3 - Salem Entire home/apt availability ranges in 2024-06")
    q3 = queries.query3_salem_availability_ranges("2024-06")
    show(q3)

    section("Query 4 - Portland Entire home/apt booking trend (Mar-Aug 2024)")
    q4 = queries.query4_portland_booking_trend("2024")
    show(q4, limit=12)

    section("Query 5 - December review counts by city and year")
    q5 = queries.query5_december_reviews_by_city_year()
    show(q5, limit=20)

    section("Query 6 - Repeat reviewers with re-availability in same month")
    q6 = queries.query6_repeat_reviewers_with_availability()
    show(q6)


if __name__ == "__main__":
    main()

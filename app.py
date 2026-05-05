"""
Basic Streamlit frontend for the Stage 3 prototype.

Run with:
    streamlit run app.py
"""

import pandas as pd
import streamlit as st

import queries


st.set_page_config(page_title="Airbnb on MongoDB - Stage 3", layout="wide")

st.title("Airbnb on MongoDB - Stage 3 Prototype")
st.caption("CS498 - Stage 2 design implemented on MongoDB Atlas")

QUERY_LABELS = {
    "Q1 - Portland listings available on 2 dates": "q1",
    "Q2 - Neighborhoods with no listings for a month": "q2",
    "Q3 - Salem Entire home availability ranges": "q3",
    "Q4 - Portland Entire home booking trend (Mar-Aug)": "q4",
    "Q5 - December reviews by city and year": "q5",
    "Q6 - Repeat reviewers with re-availability": "q6",
}

choice = st.sidebar.selectbox("Choose a query", list(QUERY_LABELS.keys()))
key = QUERY_LABELS[choice]

st.subheader(choice)


def show_dataframe(rows):
    if not rows:
        st.info("No results.")
        return
    df = pd.DataFrame(rows)
    st.write(f"{len(df)} row(s)")
    st.dataframe(df, use_container_width=True)


if key == "q1":
    col1, col2 = st.columns(2)
    start = col1.text_input("Start date (YYYY-MM-DD)", value="2024-06-15")
    end = col2.text_input("End date (YYYY-MM-DD)", value="2024-06-16")
    if st.button("Run Q1"):
        with st.spinner("Querying MongoDB..."):
            rows = queries.query1_portland_available(start, end)
        show_dataframe(rows)

elif key == "q2":
    month = st.text_input("Month (YYYY-MM)", value="2024-06")
    if st.button("Run Q2"):
        with st.spinner("Querying MongoDB..."):
            rows = queries.query2_neighborhoods_no_listings(month)
        show_dataframe(rows)

elif key == "q3":
    month = st.text_input("Month (YYYY-MM)", value="2024-06")
    if st.button("Run Q3"):
        with st.spinner("Scanning calendar arrays..."):
            rows = queries.query3_salem_availability_ranges(month)
        show_dataframe(rows)

elif key == "q4":
    year = st.text_input("Year (YYYY)", value="2024")
    if st.button("Run Q4"):
        with st.spinner("Aggregating bookable nights..."):
            rows = queries.query4_portland_booking_trend(year)
        show_dataframe(rows)
        if rows:
            df = pd.DataFrame(rows).set_index("month")
            st.bar_chart(df)

elif key == "q5":
    if st.button("Run Q5"):
        with st.spinner("Aggregating reviews..."):
            rows = queries.query5_december_reviews_by_city_year()
        show_dataframe(rows)

elif key == "q6":
    if st.button("Run Q6"):
        with st.spinner("Finding repeat reviewers..."):
            rows = queries.query6_repeat_reviewers_with_availability()
        if not rows:
            st.info("No matching repeat-reviewer cases.")
        else:
            st.write(f"{len(rows)} case(s)")
            for r in rows:
                with st.expander(f"{r['name']} - {r['month']} (reviewer: {r['reviewer_name']})"):
                    st.write(
                        {
                            "url": r.get("url"),
                            "host_name": r.get("host_name"),
                            "minimum_nights": r.get("minimum_nights"),
                            "maximum_nights": r.get("maximum_nights"),
                        }
                    )
                    if r.get("description"):
                        st.markdown("**Description**")
                        st.write(r["description"])
                    others = r.get("other_listings_by_host") or []
                    st.markdown(f"**Other listings by host in same city ({len(others)})**")
                    if others:
                        st.dataframe(pd.DataFrame(others), use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption("Data: airbnb_stage3 on MongoDB Atlas")

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient


load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI"))
db = client["airbnb_stage3"]

CITY_CONFIG = {
    "LosAngeles": "Los Angeles",
    "Portland": "Portland",
    "Salem": "Salem",
    "SanDiego": "San Diego",
}

# Cambia este número si quieres cargar más o menos datos.
# 1000 por ciudad es suficiente para un prototype rápido.
MAX_LISTINGS_PER_CITY = 1000
BATCH_SIZE = 200


def safe_int(value):
    if pd.isna(value):
        return None
    try:
        return int(value)
    except Exception:
        return None


def safe_float(value):
    if pd.isna(value):
        return None
    try:
        return float(value)
    except Exception:
        return None


def clean_price(value):
    if pd.isna(value):
        return None
    try:
        return float(str(value).replace("$", "").replace(",", "").strip())
    except Exception:
        return None


def clean_bool(value):
    return str(value).lower() == "t"


def get_existing_file(folder, possible_names):
    for name in possible_names:
        path = folder / name
        if path.exists():
            return path
    raise FileNotFoundError(f"Missing file in {folder}. Tried: {possible_names}")


def existing_columns(csv_path, wanted_columns):
    header = pd.read_csv(csv_path, nrows=0)
    return [col for col in wanted_columns if col in header.columns]


def insert_in_batches(collection, docs, batch_size=BATCH_SIZE):
    for i in range(0, len(docs), batch_size):
        collection.insert_many(docs[i:i + batch_size])


def load_city(folder_name, city_name):
    folder = Path(folder_name)

    listings_path = get_existing_file(folder, ["listings.csv", "listings.csv.gz"])
    calendar_path = get_existing_file(folder, ["calendar.csv", "calendar.csv.gz"])
    reviews_path = get_existing_file(folder, ["reviews.csv", "reviews.csv.gz"])
    neighbourhoods_path = get_existing_file(
        folder,
        ["neighbourhoods.csv", "neighborhoods.csv"]
    )

    print("\n==============================")
    print(f"Loading {city_name}")
    print("==============================")

    listing_cols = existing_columns(listings_path, [
        "id",
        "listing_url",
        "name",
        "description",
        "neighbourhood",
        "neighbourhood_cleansed",
        "room_type",
        "property_type",
        "accommodates",
        "amenities",
        "price",
        "minimum_nights",
        "maximum_nights",
        "number_of_reviews",
        "last_review",
        "reviews_per_month",
        "availability_365",
        "review_scores_rating",
        "host_id",
        "host_name",
        "latitude",
        "longitude",
    ])

    calendar_cols = existing_columns(calendar_path, [
        "listing_id",
        "date",
        "available",
        "price",
        "adjusted_price",
        "minimum_nights",
        "maximum_nights",
    ])

    review_cols = existing_columns(reviews_path, [
        "id",
        "listing_id",
        "date",
        "reviewer_id",
        "reviewer_name",
        "comments",
    ])

    print("Reading listings subset...")
    listings = pd.read_csv(
        listings_path,
        usecols=listing_cols,
        nrows=MAX_LISTINGS_PER_CITY
    )

    valid_listing_ids = set(listings["id"].tolist())

    print(f"Using subset: {len(listings)} listings")

    print("Reading and filtering calendar...")
    calendar_chunks = []

    for chunk in pd.read_csv(calendar_path, usecols=calendar_cols, chunksize=500_000):
        chunk = chunk[chunk["listing_id"].isin(valid_listing_ids)]
        if not chunk.empty:
            calendar_chunks.append(chunk)

    if calendar_chunks:
        calendar = pd.concat(calendar_chunks, ignore_index=True)
    else:
        calendar = pd.DataFrame(columns=calendar_cols)

    print(f"Filtered calendar rows: {len(calendar)}")

    print("Reading and filtering reviews...")
    review_chunks = []

    for chunk in pd.read_csv(reviews_path, usecols=review_cols, chunksize=300_000):
        chunk = chunk[chunk["listing_id"].isin(valid_listing_ids)]
        if not chunk.empty:
            review_chunks.append(chunk)

    if review_chunks:
        reviews = pd.concat(review_chunks, ignore_index=True)
    else:
        reviews = pd.DataFrame(columns=review_cols)

    print(f"Filtered reviews: {len(reviews)}")

    print("Reading neighborhoods...")
    neighbourhoods = pd.read_csv(neighbourhoods_path)

    print("Cleaning calendar data...")
    if "available" in calendar.columns:
        calendar["available"] = calendar["available"].apply(clean_bool)

    if "date" in calendar.columns:
        calendar["date"] = pd.to_datetime(calendar["date"], errors="coerce").dt.strftime("%Y-%m-%d")

    if "price" in calendar.columns:
        calendar["price"] = calendar["price"].apply(clean_price)
    else:
        calendar["price"] = None

    if "adjusted_price" in calendar.columns:
        calendar["adjusted_price"] = calendar["adjusted_price"].apply(clean_price)
    else:
        calendar["adjusted_price"] = None

    print("Cleaning reviews data...")
    if "date" in reviews.columns:
        reviews["date"] = pd.to_datetime(reviews["date"], errors="coerce").dt.strftime("%Y-%m-%d")

    print("Grouping calendar rows by listing_id...")
    calendar_groups = {
        listing_id: group
        for listing_id, group in calendar.groupby("listing_id")
    }

    print("Building listing documents...")
    listing_docs = []

    for _, row in listings.iterrows():
        listing_id = row.get("id")
        cal_rows = calendar_groups.get(listing_id)

        calendar_array = []

        if cal_rows is not None:
            for _, c in cal_rows.iterrows():
                calendar_array.append({
                    "date": c.get("date"),
                    "available": bool(c.get("available")),
                    "price": c.get("price"),
                    "adjusted_price": c.get("adjusted_price"),
                    "minimum_nights": safe_int(c.get("minimum_nights")),
                    "maximum_nights": safe_int(c.get("maximum_nights")),
                })

        listing_url = row.get("listing_url") if "listing_url" in listings.columns else None
        if pd.isna(listing_url):
            listing_url = f"https://www.airbnb.com/rooms/{safe_int(row.get('id'))}"

        description = row.get("description") if "description" in listings.columns else None
        if pd.isna(description):
            description = None

        doc = {
            "listing_id": safe_int(row.get("id")),
            "city": city_name,
            "name": row.get("name"),
            "neighborhood": row.get("neighbourhood_cleansed", row.get("neighbourhood")),
            "room_type": row.get("room_type"),
            "property_type": row.get("property_type") if "property_type" in listings.columns else None,
            "accommodates": safe_int(row.get("accommodates")) if "accommodates" in listings.columns else None,
            "amenities": row.get("amenities") if "amenities" in listings.columns else None,
            "price": clean_price(row.get("price")) if "price" in listings.columns else None,
            "minimum_nights": safe_int(row.get("minimum_nights")),
            "maximum_nights": safe_int(row.get("maximum_nights")) if "maximum_nights" in listings.columns else None,
            "number_of_reviews": safe_int(row.get("number_of_reviews")),
            "last_review": row.get("last_review") if not pd.isna(row.get("last_review")) else None,
            "reviews_per_month": safe_float(row.get("reviews_per_month")),
            "availability_365": safe_int(row.get("availability_365")) if "availability_365" in listings.columns else None,
            "review_scores": {
                "rating": safe_float(row.get("review_scores_rating")) if "review_scores_rating" in listings.columns else None
            },
            "listing_url": listing_url,
            "description": description,
            "host": {
                "host_id": safe_int(row.get("host_id")),
                "host_name": row.get("host_name")
            },
            "location": {
                "latitude": safe_float(row.get("latitude")),
                "longitude": safe_float(row.get("longitude"))
            },
            "calendar": calendar_array
        }

        listing_docs.append(doc)

    print("Building review documents...")
    review_docs = []

    for _, row in reviews.iterrows():
        comments = row.get("comments") if "comments" in reviews.columns else None
        if pd.isna(comments):
            comments = None

        review_docs.append({
            "review_id": safe_int(row.get("id")),
            "listing_id": safe_int(row.get("listing_id")),
            "city": city_name,
            "date": row.get("date"),
            "reviewer_id": safe_int(row.get("reviewer_id")),
            "reviewer_name": row.get("reviewer_name"),
            "comments": comments
        })

    print("Building neighborhood documents...")
    neighbourhood_col = "neighbourhood" if "neighbourhood" in neighbourhoods.columns else "neighborhood"

    neighborhood_docs = []
    seen = set()

    for _, row in neighbourhoods.iterrows():
        neighborhood = row.get(neighbourhood_col)
        key = (city_name, neighborhood)

        if neighborhood and key not in seen:
            neighborhood_docs.append({
                "city": city_name,
                "neighborhood": neighborhood
            })
            seen.add(key)

    print("Deleting old data for this city from Atlas...")
    db.listings.delete_many({"city": city_name})
    db.reviews.delete_many({"city": city_name})
    db.neighborhoods.delete_many({"city": city_name})

    print("Inserting listings into Atlas...")
    if listing_docs:
        insert_in_batches(db.listings, listing_docs)

    print("Inserting reviews into Atlas...")
    if review_docs:
        insert_in_batches(db.reviews, review_docs)

    print("Inserting neighborhoods into Atlas...")
    if neighborhood_docs:
        insert_in_batches(db.neighborhoods, neighborhood_docs)

    print(f"Finished loading {city_name}")
    print(f"Listings inserted: {len(listing_docs)}")
    print(f"Reviews inserted: {len(review_docs)}")
    print(f"Neighborhoods inserted: {len(neighborhood_docs)}")


def main():
    for folder_name, city_name in CITY_CONFIG.items():
        load_city(folder_name, city_name)

    print("\n==============================")
    print("All cities loaded successfully")
    print("==============================")
    print("Total listings:", db.listings.count_documents({}))
    print("Total reviews:", db.reviews.count_documents({}))
    print("Total neighborhoods:", db.neighborhoods.count_documents({}))


if __name__ == "__main__":
    main()
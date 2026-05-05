import os

from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING


load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI"))
db = client["airbnb_stage3"]

print("Creating indexes...")

db.listings.create_index([("city", ASCENDING), ("room_type", ASCENDING)])
db.listings.create_index([("city", ASCENDING), ("neighborhood", ASCENDING)])
db.listings.create_index([("city", ASCENDING), ("host.host_id", ASCENDING)])
db.listings.create_index([("city", ASCENDING), ("review_scores.rating", DESCENDING)])
db.listings.create_index([("calendar.date", ASCENDING), ("calendar.available", ASCENDING)])

db.reviews.create_index([("city", ASCENDING), ("date", ASCENDING)])
db.reviews.create_index([
    ("listing_id", ASCENDING),
    ("reviewer_id", ASCENDING),
    ("date", ASCENDING)
])

db.neighborhoods.create_index(
    [("city", ASCENDING), ("neighborhood", ASCENDING)],
    unique=True
)

print("Indexes created successfully.")
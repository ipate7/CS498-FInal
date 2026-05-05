import os

from dotenv import load_dotenv
from pymongo import MongoClient


load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI"))
db = client["airbnb_stage3"]

print("Listings:", db.listings.count_documents({}))
print("Reviews:", db.reviews.count_documents({}))
print("Neighborhoods:", db.neighborhoods.count_documents({}))

print("\nListings by city:")
for city in ["Los Angeles", "Portland", "Salem", "San Diego"]:
    count = db.listings.count_documents({"city": city})
    print(city, count)

print("\nReviews by city:")
for city in ["Los Angeles", "Portland", "Salem", "San Diego"]:
    count = db.reviews.count_documents({"city": city})
    print(city, count)

import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

uri = os.getenv("MONGODB_URI")

client = MongoClient(uri)
db = client["airbnb_stage3"]

db.test.insert_one({"message": "MongoDB Atlas connection works"})
print("Connected successfully.")
print(db.test.find_one({"message": "MongoDB Atlas connection works"}))

import certifi
from pymongo import MongoClient
from pymongo.collection import Collection

from app.config import MONGODB_URI, DATABASE_NAME, COLLECTION_NAME


def get_collection() -> tuple[MongoClient, Collection]:
    if not MONGODB_URI:
        raise RuntimeError("MONGODB_URI is not configured.")

    client = MongoClient(
        MONGODB_URI,
        tls=True,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=15000,
        connectTimeoutMS=15000,
    )
    client.admin.command("ping")
    return client, client[DATABASE_NAME][COLLECTION_NAME]


def fetch_mobile_data() -> list[dict]:
    client, collection = get_collection()
    try:
        records = list(collection.find({}, {"_id": 0}))
        print(f"Fetched {len(records)} mobile records from MongoDB")
        return records
    finally:
        client.close()

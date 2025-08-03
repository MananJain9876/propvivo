# database.py
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import os
from datetime import datetime
import asyncio # Import asyncio for async operations

# Configuration for MongoDB connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.getenv("DATABASE_NAME", "propvivo_db")

# Global variables to hold client and database instance
db_client: MongoClient = None
db = None

async def connect_to_mongo():
    """Connects to MongoDB on application startup."""
    global db_client, db
    try:
        db_client = MongoClient(MONGO_URI)
        # The ping command is cheap and does not require auth.
        # It confirms that the client can connect to the server.
        await db_client.admin.command('ping') # Use await for async ping
        db = db_client # Select the database
        print(f"Successfully connected to MongoDB: {MONGO_URI}, Database: {DATABASE_NAME}")
    except ConnectionFailure as e:
        print(f"ERROR: Could not connect to MongoDB at {MONGO_URI}. Please ensure MongoDB is running. Details: {e}")
        raise

async def close_mongo_connection():
    """Closes the MongoDB connection on application shutdown."""
    global db_client
    if db_client:
        db_client.close()
        print("Disconnected from MongoDB.")

def get_database():
    """Returns the MongoDB database instance."""
    if db is None:
        raise ConnectionFailure("MongoDB database not initialized. Call connect_to_mongo first.")
    return db

# Function to initialize data (called once on startup)
async def initialize_data():
    db_instance = get_database()

    users_collection = db_instance["users"]
    groups_collection = db_instance["chat_groups"]
    messages_collection = db_instance["messages"]

    # Create users if they don't exist
    user_data =
    
    inserted_user_ids = {}
    for user_info in user_data:
        existing_user = await users_collection.find_one({"email": user_info["email"]})
        if not existing_user:
            result = await users_collection.insert_one(user_info)
            inserted_user_ids[user_info["name"]] = result.inserted_id
        else:
            inserted_user_ids[user_info["name"]] = existing_user["_id"]

    # Create a chat group if it doesn't exist
    group_name = "Project Alpha Sync"
    existing_group = await groups_collection.find_one({"name": group_name})

    if not existing_group:
        group_id = (await groups_collection.insert_one({
            "name": group_name,
            "created_by_user_id": inserted_user_ids["Alice"], # Alice created the group
            "members": list(inserted_user_ids.values()), # All users are members
            "created_at": datetime.utcnow()
        })).inserted_id
        
        # Add preloaded chat messages [1]
        preloaded_messages = [
            {"group_id": group_id, "sender_id": inserted_user_ids["Alice"], "sender_name": "Alice", "content": "Hi team, we need to schedule a sync-up soon.", "timestamp": datetime.utcnow()},
            {"group_id": group_id, "sender_id": inserted_user_ids, "sender_name": "Bob", "content": "Sounds good! I'm free Tuesday afternoon.", "timestamp": datetime.utcnow()},
            {"group_id": group_id, "sender_id": inserted_user_ids["Charlie"], "sender_name": "Charlie", "content": "I can do Tuesday as well, or Wednesday morning.", "timestamp": datetime.utcnow()},
            {"group_id": group_id, "sender_id": inserted_user_ids["Alice"], "sender_name": "Alice", "content": "Great, let's aim for Tuesday then. What time works best for everyone?", "timestamp": datetime.utcnow()}
        ]
        await messages_collection.insert_many(preloaded_messages)
        print("Initial data (users, group, preloaded messages) inserted.")
    else:
        print("Initial data already exists.")
import os
from pymongo import MongoClient
from pymongo.server_api import ServerApi
from datetime import datetime

# --- Connection Setup ---
# MONGO_CONNECTION_STRING = os.getenv("MONGO_CONNECTION_STRING")
MONGO_CONNECTION_STRING ="mongodb+srv://hk07hrs2004_db_user:ao792we2mTzTMbwV@cluster0.lpobbix.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

if not MONGO_CONNECTION_STRING:
    raise ValueError("No MONGO_CONNECTION_STRING found in environment variables.")

client = MongoClient(MONGO_CONNECTION_STRING, server_api=ServerApi('1'))
db = client.restaurant_db  # Use your desired database name

# --- Define Collections (like tables) ---
# We use 3 collections now. The menu is hardcoded below.
order_items_collection = db.order_items
order_tracking_collection = db.order_tracking
counters_collection = db.counters

# --- Menu Prices (from your SQL file) ---
# This REPLACES the 'menu_items' collection in MongoDB.
# Make sure your Dialogflow 'food-item' entities match these lowercase names.
MENU_PRICES = {
    'Pav Bhaji': 6.00,
    'Chhole Bhature': 7.00,
    'Pizza': 8.00,
    'Mango Lassi': 5.00,
    'Masala dosa': 6.00,
    'Vegetable Biryani': 9.00,
    'Vada Pav': 4.00,
    'Rava Dosa': 7.00,
    'Samosa': 5.00
}

def get_next_order_id():
    """
    This function increments and returns the next order_id from a 'counters' collection.
    This mimics an SQL auto-incrementing ID.
    """
    try:
        # Find the counter for 'order_id' and increment it by 1
        counter_doc = counters_collection.find_one_and_update(
            {'_id': 'order_id'},
            {'$inc': {'sequence_value': 1}},
            upsert=True,  # Creates the document if it doesn't exist
            return_document=True # Returns the *updated* document
        )
        return counter_doc['sequence_value']
    except Exception as e:
        print(f"Error getting next order ID: {e}")
        return -1

def insert_order_item(food_item, quantity, order_id):
    """
    Inserts a single item into the order_items_collection.
    """
    try:
        order_items_collection.insert_one({
            'order_id': order_id,
            'food_item': food_item, # Stored as sent by Dialogflow
            'quantity': int(quantity) # Ensure quantity is an int
        })
        return 1  # Success code
    except Exception as e:
        print(f"Error inserting order item: {e}")
        return -1  # Failure code (as expected by main.py)

def insert_order_tracking(order_id, status):
    """
    Inserts or updates the tracking status for an order.
    """
    try:
        # Use 'upsert=True' to create a new doc or update if it exists
        order_tracking_collection.update_one(
            {'order_id': order_id},
            {'$set': {'status': status, 'last_updated': datetime.utcnow()}},
            upsert=True
        )
        return 1  # Success
    except Exception as e:
        print(f"Error inserting order tracking: {e}")
        return -1

def get_order_status(order_id: int):
    """
    Retrieves the current status of an order from the order_tracking collection.
    """
    try:
        document = order_tracking_collection.find_one({'order_id': order_id})
        if document:
            return document['status']
        else:
            return None  # No order found
    except Exception as e:
        print(f"Error getting order status: {e}")
        return None

def get_total_order_price(order_id: int):
    """
    Calculates the total price of an order by fetching items 
    and using the hardcoded MENU_PRICES dictionary.
    """
    try:
        # 1. Find all items for the given order_id
        order_items = order_items_collection.find({'order_id': order_id})
        
        total_price = 0
        
        # 2. Loop through the items and calculate price
        for item in order_items:
            # Get item name from DB and convert to lowercase for lookup
            food_item_name = item['food_item'].lower() 
            quantity = item['quantity']
            
            # 3. Find the price in our hardcoded dictionary
            # .get(key, 0) safely returns 0 if the item is not found
            price = MENU_PRICES.get(food_item_name, 0) 
            
            total_price += price * quantity

        return total_price

    except Exception as e:
        print(f"Error calculating total price: {e}")
        return 0  # Return 0 on error


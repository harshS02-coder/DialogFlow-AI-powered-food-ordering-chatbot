# import os
# from fastapi import FastAPI, Request
# from fastapi.responses import JSONResponse
# import db_helper  # This will import our MongoDB version
# import generic_helper
# import logging

# # --- ADD THESE TWO LINES ---
# from dotenv import load_dotenv
# load_dotenv()
# # ---------------------------

# # Configure logging
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

# app = FastAPI()

# inprogress_orders = {}

# @app.post("/")
# async def handle_request(request: Request):
#     # Retrieve the JSON data from the request
#     payload = await request.json()

#     # --- SAFER ERROR HANDLING ---
#     # We wrap everything in a try...except block
#     try:
#         # Safely get all the required information using .get()
#         query_result = payload.get('queryResult', {})
#         intent = query_result.get('intent', {}).get('displayName', '')
#         parameters = query_result.get('parameters', {})
#         output_contexts = query_result.get('outputContexts', [])
        
#         # Check if we have output_contexts before trying to access [0]
#         session_id = ""
#         if output_contexts:
#             # Safely get the session name
#             session_name = output_contexts[0].get('name', '')
#             session_id = generic_helper.extract_session_id(session_name)
        
#         if not session_id:
#             logger.error(f"Could not extract session_id from payload: {payload}")
#             # Fallback or error response
#             return JSONResponse(content={
#                 "fulfillmentText": "Sorry, I'm having trouble with this session. Please try again."
#             })

#         logger.info(f"Received intent: {intent} for session: {session_id}")

#         intent_handler_dict = {
#             'order.add - context: ongoing-order': add_to_order,
#             'order.remove - context: ongoing-order': remove_from_order,
#             'order.complete - context: ongoing-order': complete_order,
#             'track.order - context: ongoing-tracking': track_order
#         }

#         if intent in intent_handler_dict:
#             return intent_handler_dict[intent](parameters, session_id)
#         else:
#             logger.warning(f"Unhandled intent: {intent}")
#             return JSONResponse(content={
#                 "fulfillmentText": f"Sorry, I don't know how to handle the intent: {intent}"
#             })

#     except Exception as e:
#         logger.error(f"An error occurred: {e}\nPayload: {payload}", exc_info=True)
#         return JSONResponse(content={
#             "fulfillmentText": "Sorry, something went wrong on my end. Please try again."
#         })

# def save_to_db(order: dict):
#     next_order_id = db_helper.get_next_order_id()

#     # Insert individual items along with quantity in orders table
#     for food_item, quantity in order.items():
#         rcode = db_helper.insert_order_item(
#             food_item,
#             quantity,
#             next_order_id
#         )

#         if rcode == -1:
#             return -1

#     # Now insert order tracking status
#     db_helper.insert_order_tracking(next_order_id, "in progress")

#     return next_order_id

# def complete_order(parameters: dict, session_id: str):
#     if session_id not in inprogress_orders:
#         fulfillment_text = "I'm having a trouble finding your order. Sorry! Can you place a new order please?"
#     else:
#         order = inprogress_orders[session_id]
#         order_id = save_to_db(order)
#         if order_id == -1:
#             fulfillment_text = "Sorry, I couldn't process your order due to a backend error. " \
#                                "Please place a new order again"
#         else:
#             order_total = db_helper.get_total_order_price(order_id)

#             fulfillment_text = f"Awesome. We have placed your order. " \
#                                f"Here is your order id # {order_id}. " \
#                                f"Your order total is {order_total} which you can pay at the time of delivery!"

#         del inprogress_orders[session_id]

#     return JSONResponse(content={
#         "fulfillmentText": fulfillment_text
#     })


# def add_to_order(parameters: dict, session_id: str):
#     # Safely get parameters
#     food_items = parameters.get("food-item", [])
#     quantities = parameters.get("number", [])

#     if len(food_items) != len(quantities):
#         fulfillment_text = "Sorry I didn't understand. Can you please specify food items and quantities clearly?"
#     else:
#         new_food_dict = dict(zip(food_items, quantities))

#         if session_id in inprogress_orders:
#             current_food_dict = inprogress_orders[session_id]
#             current_food_dict.update(new_food_dict)
#             inprogress_orders[session_id] = current_food_dict
#         else:
#             inprogress_orders[session_id] = new_food_dict

#         order_str = generic_helper.get_str_from_food_dict(inprogress_orders[session_id])
#         fulfillment_text = f"So far you have: {order_str}. Do you need anything else?"

#     return JSONResponse(content={
#         "fulfillmentText": fulfillment_text
#     })


# def remove_from_order(parameters: dict, session_id: str):
#     if session_id not in inprogress_orders:
#         return JSONResponse(content={
#             "fulfillmentText": "I'm having a trouble finding your order. Sorry! Can you place a new order please?"
#         })
    
#     food_items = parameters.get("food-item", [])
#     current_order = inprogress_orders[session_id]

#     removed_items = []
#     no_such_items = []

#     for item in food_items:
#         if item not in current_order:
#             no_such_items.append(item)
#         else:
#             removed_items.append(item)
#             del current_order[item]

#     if len(removed_items) > 0:
#         fulfillment_text = f'Removed {",".join(removed_items)} from your order!'

#     if len(no_such_items) > 0:
#         fulfillment_text = f' Your current order does not have {",".join(no_such_items)}'

#     if len(current_order.keys()) == 0:
#         fulfillment_text += " Your order is empty!"
#     else:
#         order_str = generic_helper.get_str_from_food_dict(current_order)
#         fulfillment_text += f" Here is what is left in your order: {order_str}"

#     return JSONResponse(content={
#         "fulfillmentText": fulfillment_text
#     })


# def track_order(parameters: dict, session_id: str):
#     # --- SAFER PARAMETER HANDLING ---
#     order_id_str = parameters.get('order_id')
    
#     if not order_id_str:
#         fulfillment_text = "Sorry, I didn't get an order ID. What's the order ID you want to track?"
#         return JSONResponse(content={"fulfillmentText": fulfillment_text})

#     try:
#         order_id = int(order_id_str)
#         order_status = db_helper.get_order_status(order_id)
#         if order_status:
#             fulfillment_text = f"The order status for order id: {order_id} is: {order_status}"
#         else:
#             fulfillment_text = f"No order found with order id: {order_id}"

#     except ValueError:
#         fulfillment_text = "That doesn't seem to be a valid order ID. Can you please give me just the number?"
    
#     except Exception as e:
#         logger.error(f"Error in track_order: {e}", exc_info=True)
#         fulfillment_text = f"Sorry, I had trouble looking up order {order_id_str}."

#     return JSONResponse(content={
#         "fulfillmentText": fulfillment_text
#     })

import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import db_helper  # This will import our MongoDB version
import generic_helper
import logging

# --- ADD THESE TWO LINES ---
from dotenv import load_dotenv
load_dotenv()
# ---------------------------

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

inprogress_orders = {}

@app.post("/")
async def handle_request(request: Request):
    # Retrieve the JSON data from the request
    payload = await request.json()

    # --- SAFER ERROR HANDLING ---
    # We wrap everything in a try...except block
    try:
        # Safely get all the required information using .get()
        query_result = payload.get('queryResult', {})
        intent = query_result.get('intent', {}).get('displayName', '')
        parameters = query_result.get('parameters', {})
        output_contexts = query_result.get('outputContexts', [])
        
        # Check if we have output_contexts before trying to access [0]
        session_id = ""
        if output_contexts:
            # Safely get the session name
            session_name = output_contexts[0].get('name', '')
            session_id = generic_helper.extract_session_id(session_name)
        
        if not session_id:
            logger.error(f"Could not extract session_id from payload: {payload}")
            # Fallback or error response
            return JSONResponse(content={
                "fulfillmentText": "Sorry, I'm having trouble with this session. Please try again."
            })

        logger.info(f"Received intent: {intent} for session: {session_id}")

        intent_handler_dict = {
            'order.add': add_to_order,
            'new.order': add_to_order,
            'order.remove': remove_from_order,
            'order.complete': complete_order,
            'track.order': track_order
        }

        if intent in intent_handler_dict:
            return intent_handler_dict[intent](parameters, session_id)
        else:
            logger.warning(f"Unhandled intent: {intent}")
            return JSONResponse(content={
                "fulfillmentText": f"Sorry, I don't know how to handle the intent: {intent}"
            })

    except Exception as e:
        logger.error(f"An error occurred: {e}\nPayload: {payload}", exc_info=True)
        return JSONResponse(content={
            "fulfillmentText": "Sorry, something went wrong on my end. Please try again."
        })

def save_to_db(order: dict):
    next_order_id = db_helper.get_next_order_id()

    # Insert individual items along with quantity in orders table
    for food_item, quantity in order.items():
        rcode = db_helper.insert_order_item(
            food_item,
            quantity,
            next_order_id
        )

        if rcode == -1:
            return -1

    # Now insert order tracking status
    db_helper.insert_order_tracking(next_order_id, "in progress")

    return next_order_id

def complete_order(parameters: dict, session_id: str):
    if session_id not in inprogress_orders:
        fulfillment_text = "I'm having a trouble finding your order. Sorry! Can you place a new order please?"
    else:
        order = inprogress_orders[session_id]
        order_id = save_to_db(order)
        if order_id == -1:
            fulfillment_text = "Sorry, I couldn't process your order due to a backend error. " \
                               "Please place a new order again"
        else:
            order_total = db_helper.get_total_order_price(order_id)

            fulfillment_text = f"Awesome. We have placed your order. " \
                               f"Here is your order id # {order_id}. " \
                               f"Your order total is {order_total} which you can pay at the time of delivery!"

        del inprogress_orders[session_id]

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


def add_to_order(parameters: dict, session_id: str):
    # Safely get parameters
    food_items = parameters.get("food-item", [])
    quantities = parameters.get("number", [])

    if len(food_items) != len(quantities):
        fulfillment_text = "Sorry I didn't understand. Can you please specify food items and quantities clearly?"
    else:
        new_food_dict = dict(zip(food_items, quantities))

        if session_id in inprogress_orders:
            current_food_dict = inprogress_orders[session_id]
            current_food_dict.update(new_food_dict)
            inprogress_orders[session_id] = current_food_dict
        else:
            inprogress_orders[session_id] = new_food_dict

        order_str = generic_helper.get_str_from_food_dict(inprogress_orders[session_id])
        fulfillment_text = f"So far you have: {order_str}. Do you need anything else?"

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


def remove_from_order(parameters: dict, session_id: str):
    if session_id not in inprogress_orders:
        return JSONResponse(content={
            "fulfillmentText": "I'm having a trouble finding your order. Sorry! Can you place a new order please?"
        })
    
    food_items = parameters.get("food-item", [])
    current_order = inprogress_orders[session_id]

    removed_items = []
    no_such_items = []

    for item in food_items:
        if item not in current_order:
            no_such_items.append(item)
        else:
            removed_items.append(item)
            del current_order[item]

    if len(removed_items) > 0:
        fulfillment_text = f'Removed {",".join(removed_items)} from your order!'

    if len(no_such_items) > 0:
        fulfillment_text = f' Your current order does not have {",".join(no_such_items)}'

    if len(current_order.keys()) == 0:
        fulfillment_text += " Your order is empty!"
    else:
        order_str = generic_helper.get_str_from_food_dict(current_order)
        fulfillment_text += f" Here is what is left in your order: {order_str}"

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


def track_order(parameters: dict, session_id: str):
    # --- SAFER PARAMETER HANDLING ---
    order_id_str = parameters.get('order_id')
    
    if not order_id_str:
        fulfillment_text = "Sorry, I didn't get an order ID. What's the order ID you want to track?"
        return JSONResponse(content={"fulfillmentText": fulfillment_text})

    try:
        order_id = int(order_id_str)
        order_status = db_helper.get_order_status(order_id)
        if order_status:
            fulfillment_text = f"The order status for order id: {order_id} is: {order_status}"
        else:
            fulfillment_text = f"No order found with order id: {order_id}"

    except ValueError:
        fulfillment_text = "That doesn't seem to be a valid order ID. Can you please give me just the number?"
    
    except Exception as e:
        logger.error(f"Error in track_order: {e}", exc_info=True)
        fulfillment_text = f"Sorry, I had trouble looking up order {order_id_str}."

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


import sys
import os
from datetime import date

# Add project root to Python path
sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from Database.database_functions import (
    check_medicine_availability,
    process_refill_order
)


def notification_order_agent(
    user_id,
    medicine_id,
    medicine_name,
    quantity,
    prescription_verified
):
    """
    Notification + Mock Order Agent

    Responsibilities:
    1. Check whether the prescription is verified.
    2. Check pharmacy inventory.
    3. Create a mock refill order when all conditions are satisfied.
    4. Return a notification/action message.

    This is a prototype.
    No real pharmacy order is placed.
    """

    # -----------------------------------
    # STEP 0: VALIDATE QUANTITY
    # -----------------------------------

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):

        return {
            "status": "INVALID_QUANTITY",
            "action": "NOTIFY_USER",
            "message": "Requested quantity is invalid.",
            "medicine_name": medicine_name
        }

    if quantity <= 0:

        return {
            "status": "INVALID_QUANTITY",
            "action": "NOTIFY_USER",
            "message": "Requested quantity must be greater than zero.",
            "medicine_name": medicine_name,
            "requested_quantity": quantity
        }

    # -----------------------------------
    # STEP 1: PRESCRIPTION VERIFICATION
    # -----------------------------------

    if not prescription_verified:

        return {
            "status": "NEEDS_HUMAN_REVIEW",
            "action": "NOTIFY_PHARMACIST",
            "message": (
                "Prescription is not verified. "
                "Pharmacist verification is required "
                "before the refill order can be processed."
            ),
            "medicine_name": medicine_name
        }

    # -----------------------------------
    # STEP 2: CHECK PHARMACY INVENTORY
    # -----------------------------------

    availability = check_medicine_availability(
        medicine_name
    )

    if availability is None:

        return {
            "status": "MEDICINE_NOT_FOUND",
            "action": "NOTIFY_USER",
            "message": (
                "Medicine was not found in "
                "pharmacy inventory."
            ),
            "medicine_name": medicine_name
        }

    # -----------------------------------
    # STEP 3: CHECK STOCK
    # -----------------------------------

    available_stock = availability["stock"]
    price = availability["price"]

    if available_stock <= 0:

        return {
            "status": "OUT_OF_STOCK",
            "action": "NOTIFY_USER",
            "message": (
                f"{medicine_name} is currently "
                "out of stock."
            ),
            "medicine_name": medicine_name,
            "requested_quantity": quantity,
            "available_stock": available_stock
        }

    if available_stock < quantity:

        return {
            "status": "INSUFFICIENT_STOCK",
            "action": "NOTIFY_USER",
            "message": (
                f"Only {available_stock} units of "
                f"{medicine_name} are currently available."
            ),
            "medicine_name": medicine_name,
            "requested_quantity": quantity,
            "available_stock": available_stock
        }

    # -----------------------------------
    # STEP 4: CREATE MOCK REFILL ORDER
    # -----------------------------------

    order_date = str(date.today())

    # The database function performs the final
    # verification, expiry and inventory checks.
    result = process_refill_order(
        user_id=user_id,
        medicine_id=medicine_id,
        quantity=quantity,
        order_date=order_date
    )

    # -----------------------------------
    # STEP 5: ORDER RESULT
    # -----------------------------------

    if not result["success"]:

        return {
            "status": "ORDER_FAILED",
            "action": "NOTIFY_USER",
            "message": result["message"],
            "medicine_name": medicine_name
        }

    # -----------------------------------
    # STEP 6: SUCCESS
    # -----------------------------------

    return {
        "status": "ORDER_CREATED",
        "action": "NOTIFY_USER",
        "message": (
            f"Mock refill order created successfully "
            f"for {medicine_name}."
        ),
        "medicine_name": medicine_name,
        "quantity": quantity,
        "price_per_unit": price,
        "total_price": result["total_price"],
        "order_id": result["order_id"],
        "order_status": result["status"],
        "note": (
            "This is a simulated order for the "
            "project prototype. No real pharmacy "
            "order was placed."
        )
    }


# -----------------------------------
# DIRECT TEST
# -----------------------------------

if __name__ == "__main__":

    # Test with:
    # User ID = 1
    # Medicine XYZ = medicine_id 1
    #
    # The prescription_verified value is True here
    # so that the agent can proceed to the inventory
    # and database checks.
    #
    # The database still performs the final
    # prescription verification and expiry checks.

    result = notification_order_agent(
        user_id=1,
        medicine_id=1,
        medicine_name="Medicine XYZ",
        quantity=30,
        prescription_verified=True
    )

    print("\n--- NOTIFICATION / ORDER AGENT TEST ---")

    print(result)
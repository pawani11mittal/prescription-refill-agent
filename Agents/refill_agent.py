
from datetime import date

from Database.database_functions import (
    get_complete_refill_information,
    get_refill_information_by_prescription,
    get_ordered_medicine_ids
)


def refill_agent(user_id, prescription_id=None):

    # Get medicine refill information
    if prescription_id is not None:
        rows = get_refill_information_by_prescription(
            prescription_id
        )
    else:
        rows = get_complete_refill_information(user_id)

    # Get medicines for which an order has already been placed
    ordered_medicine_ids = get_ordered_medicine_ids(
        user_id,
        prescription_id
    )

    today = date.today()

    medicines = []
    medicines_needing_refill = []

    for row in rows:

        (
            user_name,
            medicine_name,
            quantity,
            dosage,
            frequency,
            quantity_used,
            remaining_quantity,
            refill_due_date,
            old_status
        ) = row[:9]

        # Medicine ID is the tenth field
        medicine_id = row[9] if len(row) > 9 else None

        # Convert quantities safely
        try:
            quantity = int(quantity or 0)
        except (ValueError, TypeError):
            quantity = 0

        try:
            quantity_used = int(quantity_used or 0)
        except (ValueError, TypeError):
            quantity_used = 0

        try:
            remaining_quantity = int(
                remaining_quantity
                if remaining_quantity is not None
                else quantity - quantity_used
            )
        except (ValueError, TypeError):
            remaining_quantity = quantity - quantity_used

        days_until_due = None

        # Check whether an order already exists
        if medicine_id in ordered_medicine_ids:

            status = "ORDERED"

        elif not refill_due_date:

            status = "NO REFILL TRACKING"

        else:

            try:
                due_date = date.fromisoformat(
                    str(refill_due_date)
                )

                days_until_due = (
                    due_date - today
                ).days

                if remaining_quantity <= 0 or days_until_due < 0:

                    status = "OVERDUE"

                elif days_until_due == 0:

                    status = "DUE SOON"

                else:

                    status = "NOT DUE"

            except (ValueError, TypeError):

                status = "NO REFILL TRACKING"

        # Create medicine information
        medicine = {
            "medicine_id": medicine_id,
            "user_name": user_name,
            "medicine_name": medicine_name,
            "quantity": quantity,
            "dosage": dosage,
            "frequency": frequency,
            "quantity_used": quantity_used,
            "remaining_quantity": remaining_quantity,
            "refill_due_date": refill_due_date,
            "days_until_due": days_until_due,
            "status": status
        }

        medicines.append(medicine)

        # Only un-ordered medicines needing a refill
        # should appear in the pending refill list
        if status in ["DUE SOON", "OVERDUE"]:

            medicines_needing_refill.append(medicine)

    # Determine overall refill status
    if medicines_needing_refill:

        overall_status = "REFILL REQUIRED"

    else:

        overall_status = "ALL MEDICINES ON TRACK"

    return {
        "user_id": user_id,
        "prescription_id": prescription_id,
        "overall_status": overall_status,
        "medicines": medicines,
        "medicines_needing_refill": medicines_needing_refill
    }

import sys
import os

# Add the project root folder to Python's path
sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from Database.database_functions import (
    get_complete_refill_information,
    get_refill_information_by_prescription
)

from datetime import datetime


def refill_agent(user_id, prescription_id=None):
    """
    Refill Management Agent

    Checks medicine refill information and determines:
    - Remaining quantity
    - Refill due date
    - Refill status
    - Which medicines need attention

    If prescription_id is provided, only medicines
    belonging to that prescription are checked.
    """

    # --------------------------------------------------
    # Get refill information
    # --------------------------------------------------

    if prescription_id is not None:

        refill_information = get_refill_information_by_prescription(
            prescription_id
        )

    else:

        # Keep the old user-level functionality
        refill_information = get_complete_refill_information(
            user_id
        )

    # --------------------------------------------------
    # Check if refill information exists
    # --------------------------------------------------

    if not refill_information:

        return {
            "status": "NO_REFILL_DATA",
            "message": "No refill information found for this prescription.",
            "refills": []
        }

    refills = []

    # --------------------------------------------------
    # Process each medicine
    # --------------------------------------------------

    for record in refill_information:

        (
            user_name,
            medicine_name,
            prescribed_quantity,
            dosage,
            frequency,
            quantity_used,
            remaining_quantity,
            refill_due_date,
            refill_status
        ) = record

        # If a medicine does not have refill information yet
        if refill_due_date is None:

            refills.append({
                "medicine_name": medicine_name,
                "prescribed_quantity": prescribed_quantity,
                "dosage": dosage,
                "frequency": frequency,
                "quantity_used": quantity_used,
                "remaining_quantity": remaining_quantity,
                "refill_due_date": None,
                "days_until_refill": None,
                "status": "NO REFILL DATA"
            })

            continue

        # --------------------------------------------------
        # Calculate days until refill
        # --------------------------------------------------

        due_date = datetime.strptime(
            refill_due_date,
            "%Y-%m-%d"
        ).date()

        today = datetime.today().date()

        days_until_refill = (
            due_date - today
        ).days

        # --------------------------------------------------
        # Determine refill status
        # --------------------------------------------------

        if days_until_refill < 0:

            status = "OVERDUE"

        elif days_until_refill <= 3:

            status = "DUE SOON"

        else:

            status = "NOT DUE"

        # --------------------------------------------------
        # Store medicine refill information
        # --------------------------------------------------

        refills.append({
            "medicine_name": medicine_name,
            "prescribed_quantity": prescribed_quantity,
            "dosage": dosage,
            "frequency": frequency,
            "quantity_used": quantity_used,
            "remaining_quantity": remaining_quantity,
            "refill_due_date": refill_due_date,
            "days_until_refill": days_until_refill,
            "status": status
        })

    # --------------------------------------------------
    # Find medicines requiring refill
    # --------------------------------------------------

    medicines_needing_refill = []

    for refill in refills:

        if refill["status"] in [
            "DUE SOON",
            "OVERDUE"
        ]:

            medicines_needing_refill.append(
                refill["medicine_name"]
            )

    # --------------------------------------------------
    # Determine overall status
    # --------------------------------------------------

    if medicines_needing_refill:

        overall_status = "REFILL_REQUIRED"

        message = (
            "One or more medicines are due for refill "
            "or will be due soon."
        )

    else:

        overall_status = "NO_REFILL_REQUIRED"

        message = (
            "No medicines currently require a refill."
        )

    # --------------------------------------------------
    # Return Agent 3 result
    # --------------------------------------------------

    return {
        "status": overall_status,
        "message": message,
        "user_name": user_name,
        "prescription_id": prescription_id,
        "refills": refills,
        "medicines_needing_refill": medicines_needing_refill
    }


# --------------------------------------------------
# DIRECT TEST
# --------------------------------------------------

if __name__ == "__main__":

    # Alex Morgan's user ID
    user_id = 1

    # Prescription containing the OCR medicines
    prescription_id = 13

    result = refill_agent(
        user_id=user_id,
        prescription_id=prescription_id
    )

    print("\n--- REFILL AGENT RESULT ---")

    print(result)
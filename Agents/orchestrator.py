import sys
import os

# Add project root to Python path
PROJECT_ROOT = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

sys.path.append(PROJECT_ROOT)


# ------------------------------------------------------------
# IMPORT AGENTS
# ------------------------------------------------------------

from Agents.prescription_agent import prescription_agent
from Agents.policy_agent import policy_agent
from Agents.refill_agent import refill_agent
from Agents.human_verification import human_verification
from Agents.user_confirmation import user_confirmation
from Agents.notification_order_agent import notification_order_agent


# ------------------------------------------------------------
# IMPORT DATABASE FUNCTIONS
# ------------------------------------------------------------

from Database.database_functions import (
    connect_database,
    update_prescription_status
)


# ------------------------------------------------------------
# HELPER FUNCTION
# ------------------------------------------------------------

def normalize_name(name):
    """
    Normalizes medicine names for comparison.

    Example:
    'Amoxicillin 500mg' -> 'amoxicillin500mg'
    """

    import re

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(name).lower()
    )


# ------------------------------------------------------------
# MAIN ORCHESTRATOR
# ------------------------------------------------------------

def run_orchestrator(
    user_id,
    prescription_id,
    prescription_image_path,
    pharmacist_decision,
    user_decision
):
    """
    Main Agentic Workflow

    Workflow:

    1. Prescription Understanding
    2. Policy / RAG Check
    3. Human Pharmacist Verification
    4. Refill Management
    5. User Confirmation
    6. Prepare Refill Orders
    7. Notification / Mock Order
    8. Final Workflow Status

    This is a prototype.
    No real pharmacy order is placed.
    """

    workflow = {
        "workflow_status": "STARTED",
        "user_id": user_id,
        "prescription_id": prescription_id,
        "steps": []
    }

    # ========================================================
    # STEP 1 - PRESCRIPTION UNDERSTANDING
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 1: PRESCRIPTION UNDERSTANDING AGENT")
    print("=" * 60)

    # Check whether prescription image exists
    if not os.path.exists(prescription_image_path):

        workflow["workflow_status"] = "STOPPED"

        workflow["message"] = (
            "Prescription image could not be found."
        )

        return workflow

    prescription_result = prescription_agent(
        prescription_image_path
    )

    workflow["steps"].append({
        "agent": "Prescription Understanding Agent",
        "status": prescription_result.get("status"),
        "result": prescription_result
    })

    if prescription_result.get("status") != "EXTRACTED":

        workflow["workflow_status"] = "NEEDS_HUMAN_REVIEW"

        workflow["message"] = (
            "Prescription information could not be extracted clearly."
        )

        return workflow

    print("Prescription extracted successfully.")

    # ========================================================
    # STEP 1B - DATABASE CONSISTENCY CHECK
    # ========================================================

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT medicine_name
        FROM medicines
        WHERE prescription_id = ?
        """,
        (prescription_id,)
    )

    database_medicines = [
        row[0]
        for row in cursor.fetchall()
    ]

    connection.close()

    extracted_names = {
        normalize_name(
            medicine.get("medicine_name")
        )
        for medicine in prescription_result.get("medicines", [])
    }

    database_names = {
        normalize_name(name)
        for name in database_medicines
    }

    # No database medicines
    if not database_names:

        workflow["workflow_status"] = "STOPPED"

        workflow["message"] = (
            "No medicines were found for the selected "
            "database prescription."
        )

        workflow["steps"].append({
            "agent": "Prescription-Database Consistency Check",
            "status": "NO_DATABASE_MEDICINES",
            "result": {}
        })

        return workflow

    # Compare extracted prescription with database
    if extracted_names != database_names:

        workflow["workflow_status"] = "NEEDS_HUMAN_REVIEW"

        workflow["message"] = (
            "The uploaded prescription does not match the "
            "selected database prescription. Human review is required."
        )

        workflow["steps"].append({
            "agent": "Prescription-Database Consistency Check",
            "status": "MISMATCH",
            "result": {
                "extracted_medicines": list(extracted_names),
                "database_medicines": list(database_names)
            }
        })

        print(
            "\nWARNING: Uploaded prescription does not "
            "match the selected database prescription."
        )

        print(
            "Extracted medicines:",
            extracted_names
        )

        print(
            "Database medicines:",
            database_names
        )

        return workflow

    print(
        "Prescription matches the selected "
        "database prescription."
    )

    print("\nMedicines extracted:")

    for medicine in prescription_result.get("medicines", []):

        print(
            medicine.get("medicine_name"),
            "| Quantity:",
            medicine.get("quantity"),
            "| Dosage:",
            medicine.get("dosage"),
            "| Frequency:",
            medicine.get("frequency")
        )

    # ========================================================
    # STEP 2 - POLICY / RAG AGENT
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 2: POLICY / RAG AGENT")
    print("=" * 60)

    policy_result = policy_agent(
        prescription_result
    )

    workflow["steps"].append({
        "agent": "Policy / RAG Agent",
        "status": policy_result.get("status"),
        "result": policy_result
    })

    print(
        "Policy status:",
        policy_result.get("status")
    )

    if policy_result.get("status") == "NEEDS_HUMAN_REVIEW":

        workflow["workflow_status"] = "NEEDS_HUMAN_REVIEW"

        workflow["message"] = (
            "Prescription requires pharmacist review."
        )

        return workflow

    # ========================================================
    # STEP 3 - HUMAN PHARMACIST VERIFICATION
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 3: HUMAN PHARMACIST VERIFICATION")
    print("=" * 60)

    verification_result = human_verification(
        prescription_result,
        pharmacist_decision
    )

    workflow["steps"].append({
        "agent": "Human Pharmacist Verification",
        "status": verification_result.get("status"),
        "result": verification_result
    })

    print(
        "Pharmacist decision:",
        pharmacist_decision
    )

    print(
        "Verification status:",
        verification_result.get("status")
    )

    # Pharmacist rejected or did not approve
    if verification_result.get("status") != "VERIFIED":

        workflow["workflow_status"] = "STOPPED"

        workflow["message"] = (
            "Prescription was not verified by the pharmacist."
        )

        return workflow

    # Update database verification status
    update_prescription_status(
        prescription_id,
        "VERIFIED"
    )

    print(
        "Prescription status updated to VERIFIED."
    )

    # ========================================================
    # STEP 4 - REFILL MANAGEMENT AGENT
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 4: REFILL MANAGEMENT AGENT")
    print("=" * 60)

    refill_result = refill_agent(
        user_id=user_id,
        prescription_id=prescription_id
    )

    workflow["steps"].append({
        "agent": "Refill Management Agent",
        "status": refill_result.get("status"),
        "result": refill_result
    })

    print(
        "Refill status:",
        refill_result.get("status")
    )

    print(
        "Message:",
        refill_result.get("message")
    )

    # No refill data
    if refill_result.get("status") == "NO_REFILL_DATA":

        workflow["workflow_status"] = "COMPLETED"

        workflow["message"] = (
            "No refill information is available."
        )

        return workflow

    # No medicines need refill
    if refill_result.get("status") == "NO_REFILL_REQUIRED":

        workflow["workflow_status"] = "COMPLETED"

        workflow["message"] = (
            "No medicines currently require a refill."
        )

        return workflow

    # ========================================================
    # SHOW REFILL INFORMATION
    # ========================================================

    print("\nRefill information:")

    for refill in refill_result.get("refills", []):

        print(
            "-",
            refill.get("medicine_name"),
            "| Remaining:",
            refill.get("remaining_quantity"),
            "| Due:",
            refill.get("refill_due_date"),
            "| Status:",
            refill.get("status")
        )

    # ========================================================
    # STEP 5 - USER CONFIRMATION
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 5: USER CONFIRMATION")
    print("=" * 60)

    confirmation_result = user_confirmation(
        user_decision
    )

    workflow["steps"].append({
        "agent": "User Confirmation",
        "status": confirmation_result.get("status"),
        "result": confirmation_result
    })

    print(
        "User decision:",
        user_decision
    )

    print(
        "Confirmation status:",
        confirmation_result.get("status")
    )

    # User cancelled
    if confirmation_result.get("status") == "CANCELLED":

        workflow["workflow_status"] = "CANCELLED"

        workflow["message"] = (
            "User cancelled the refill request."
        )

        return workflow

    # Invalid user response
    if confirmation_result.get("status") != "CONFIRMED":

        workflow["workflow_status"] = "NEEDS_USER_INPUT"

        workflow["message"] = (
            "User confirmation is required."
        )

        return workflow

    print(
        "User confirmed the refill."
    )

    # ========================================================
    # STEP 6 - GET MEDICINES FROM DATABASE
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 6: PREPARING REFILL ORDERS")
    print("=" * 60)

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT medicine_id, medicine_name, quantity
        FROM medicines
        WHERE prescription_id = ?
        """,
        (prescription_id,)
    )

    medicines = cursor.fetchall()

    connection.close()

    if not medicines:

        workflow["workflow_status"] = "COMPLETED"

        workflow["message"] = (
            "No medicines were found for this prescription."
        )

        return workflow

    # ========================================================
    # STEP 7 - NOTIFICATION / ORDER AGENT
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 7: NOTIFICATION / ORDER AGENT")
    print("=" * 60)

    order_results = []

    for medicine_id, medicine_name, prescribed_quantity in medicines:

        # Find refill information for this medicine
        current_refill = None

        for refill in refill_result.get("refills", []):

            if normalize_name(
                refill.get("medicine_name")
            ) == normalize_name(medicine_name):

                current_refill = refill
                break

        # No refill record
        if current_refill is None:

            print(
                medicine_name,
                "- no refill record found."
            )

            order_results.append({
                "medicine_name": medicine_name,
                "medicine_id": medicine_id,
                "result": {
                    "status": "NO_REFILL_DATA",
                    "message": (
                        "No refill record was found "
                        "for this medicine."
                    )
                }
            })

            continue

        refill_status = current_refill.get(
            "status"
        )

        # Medicine does not need refill
        if refill_status not in [
            "DUE SOON",
            "OVERDUE"
        ]:

            print(
                medicine_name,
                "- no refill required."
            )

            continue

        print(
            "\nProcessing:",
            medicine_name
        )

        print(
            "Medicine ID:",
            medicine_id
        )

        print(
            "Quantity to order:",
            prescribed_quantity
        )

        # ----------------------------------------------------
        # CALL NOTIFICATION / ORDER AGENT
        # ----------------------------------------------------

        order_result = notification_order_agent(
            user_id=user_id,
            medicine_id=medicine_id,
            medicine_name=medicine_name,
            quantity=prescribed_quantity,
            prescription_verified=True
        )

        order_results.append({
            "medicine_name": medicine_name,
            "medicine_id": medicine_id,
            "result": order_result
        })

        print(
            "Order status:",
            order_result.get("status")
        )

    # ========================================================
    # STORE ORDER RESULTS
    # ========================================================

    workflow["steps"].append({
        "agent": "Notification / Order Agent",
        "status": "COMPLETED",
        "result": order_results
    })

    workflow["orders"] = order_results

    # ========================================================
    # STEP 8 - FINAL WORKFLOW STATUS
    # ========================================================

    print("\n" + "=" * 60)
    print("STEP 8: FINAL WORKFLOW RESULT")
    print("=" * 60)

    successful_orders = []

    for order in order_results:

        order_data = order.get(
            "result",
            {}
        )

        if order_data.get(
            "status"
        ) == "ORDER_CREATED":

            successful_orders.append(
                order
            )

    if successful_orders:

        workflow["workflow_status"] = "COMPLETED"

        workflow["message"] = (
            "Refill workflow completed successfully."
        )

    else:

        workflow["workflow_status"] = (
            "COMPLETED_WITH_ISSUES"
        )

        workflow["message"] = (
            "Refill was required, but no order "
            "was successfully created."
        )

    return workflow


# ============================================================
# DIRECT TEST
# ============================================================

if __name__ == "__main__":

    user_id = 1

    # Prescription 15 contains the medicines
    # used in the OCR demonstration.
    prescription_id = 15

    prescription_image_path = (
        "uploads/p1.png"
    )

    # Pharmacist approves the prescription.
    pharmacist_decision = "APPROVE"

    # IMPORTANT:
    # NO is used for this direct test so that
    # no mock refill order is created.
    user_decision = "NO"

    print("\n")
    print("=" * 70)
    print(
        "PRESCRIPTION-TO-REFILL MANAGEMENT AGENT"
    )
    print("=" * 70)

    print(
        "Starting complete workflow..."
    )

    result = run_orchestrator(
        user_id=user_id,
        prescription_id=prescription_id,
        prescription_image_path=prescription_image_path,
        pharmacist_decision=pharmacist_decision,
        user_decision=user_decision
    )

    # ========================================================
    # PRINT FINAL RESULT
    # ========================================================

    print("\n")
    print("=" * 70)
    print("FINAL ORCHESTRATOR RESULT")
    print("=" * 70)

    print(result)

    print("\n")
    print("=" * 70)
    print("FINAL WORKFLOW STATUS")
    print("=" * 70)

    print(
        result.get(
            "workflow_status"
        )
    )

    print("\nMESSAGE:")

    print(
        result.get(
            "message"
        )
    )

    print("\n")
    print("=" * 70)
    print("WORKFLOW FINISHED")
    print("=" * 70)
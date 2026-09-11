import json
import os


def load_policies():
    """
    Load pharmacy policies from the local knowledge base.
    """

    base_path = os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )

    policy_path = os.path.join(
        base_path,
        "Knowledge_Base",
        "pharmacy_policy.json"
    )

    with open(policy_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data["policies"]


def policy_agent(prescription_result):
    """
    Policy/RAG Agent.

    Checks prescription information against
    the pharmacy policy knowledge base.
    """

    policies = load_policies()

    results = []

    status = prescription_result.get("status")
    medicines = prescription_result.get("medicines", [])

    # --------------------------------------------------
    # CHECK 1: Prescription extraction
    # --------------------------------------------------

    if status != "EXTRACTED" or not medicines:

        for policy in policies:
            if policy["action"] == "NEEDS_HUMAN_REVIEW":
                results.append({
                    "policy_id": policy["policy_id"],
                    "title": policy["title"],
                    "action": policy["action"],
                    "message": policy["rule"]
                })

        return {
            "status": "NEEDS_HUMAN_REVIEW",
            "message": (
                "Prescription information could not be reliably extracted."
            ),
            "policy_checks": results
        }

    # --------------------------------------------------
    # CHECK 2: Required medicine information
    # --------------------------------------------------

    incomplete_medicines = []

    for medicine in medicines:

        if (
            not medicine.get("medicine_name")
            or not medicine.get("quantity")
            or not medicine.get("dosage")
            or not medicine.get("frequency")
        ):
            incomplete_medicines.append(medicine)

    if incomplete_medicines:

        for policy in policies:
            if policy["action"] == "NEEDS_HUMAN_REVIEW":
                results.append({
                    "policy_id": policy["policy_id"],
                    "title": policy["title"],
                    "action": policy["action"],
                    "message": policy["rule"]
                })

        return {
            "status": "NEEDS_HUMAN_REVIEW",
            "message": "Some prescription information is incomplete.",
            "policy_checks": results
        }

    # --------------------------------------------------
    # CHECK 3: Apply pharmacy policies
    # --------------------------------------------------

    for policy in policies:

        if policy["action"] == "REQUIRES_VERIFICATION":

            results.append({
                "policy_id": policy["policy_id"],
                "title": policy["title"],
                "action": policy["action"],
                "message": policy["rule"]
            })

        elif policy["action"] == "CHECK_INVENTORY":

            results.append({
                "policy_id": policy["policy_id"],
                "title": policy["title"],
                "action": policy["action"],
                "message": policy["rule"]
            })

    # --------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------

    return {
        "status": "POLICY_CHECK_COMPLETED",
        "message": (
            "Prescription information passed the initial policy checks."
        ),
        "medicines": medicines,
        "policy_checks": results
    }


# --------------------------------------------------
# DIRECT TEST
# --------------------------------------------------

if __name__ == "__main__":

    test_prescription = {
        "status": "NEEDS_REVIEW",
        "message": "No medicine information could be reliably extracted.",
        "medicines": []
    }

    result = policy_agent(test_prescription)

    print("\n--- POLICY AGENT RESULT ---")
    print(result)
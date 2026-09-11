def human_verification(prescription_result, pharmacist_decision):
    """
    Human Pharmacist Verification

    The pharmacist reviews the prescription information
    extracted by the AI and either approves or rejects it.

    This is a prototype simulation.
    """

    # -----------------------------------
    # Validate pharmacist decision
    # -----------------------------------

    if pharmacist_decision is None:

        return {
            "status": "NEEDS_HUMAN_REVIEW",
            "verified_by": None,
            "message": (
                "A valid pharmacist decision is required: "
                "APPROVE or REJECT."
            ),
            "prescription_data": prescription_result
        }

    decision = str(pharmacist_decision).strip().upper()

    # -----------------------------------
    # Pharmacist approves prescription
    # -----------------------------------

    if decision == "APPROVE":

        return {
            "status": "VERIFIED",
            "verified_by": "PHARMACIST",
            "message": (
                "Prescription has been verified "
                "by the pharmacist."
            ),
            "prescription_data": prescription_result
        }

    # -----------------------------------
    # Pharmacist rejects prescription
    # -----------------------------------

    elif decision == "REJECT":

        return {
            "status": "REJECTED",
            "verified_by": "PHARMACIST",
            "message": (
                "Prescription was rejected "
                "by the pharmacist."
            ),
            "prescription_data": prescription_result
        }

    # -----------------------------------
    # Invalid decision
    # -----------------------------------

    else:

        return {
            "status": "NEEDS_HUMAN_REVIEW",
            "verified_by": None,
            "message": (
                "A valid pharmacist decision is required: "
                "APPROVE or REJECT."
            ),
            "prescription_data": prescription_result
        }


# -----------------------------------
# DIRECT TEST
# -----------------------------------

if __name__ == "__main__":

    test_prescription = {
        "status": "EXTRACTED",
        "medicines": [
            {
                "medicine_name": "Amoxicillin 500mg",
                "quantity": 20
            }
        ]
    }

    result = human_verification(
        prescription_result=test_prescription,
        pharmacist_decision="APPROVE"
    )

    print("\n--- HUMAN VERIFICATION RESULT ---")

    print(result)
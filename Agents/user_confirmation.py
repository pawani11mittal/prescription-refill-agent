def user_confirmation(user_decision):
    """
    User Confirmation Step

    The user decides whether they want to proceed
    with the refill after being notified.

    This is a prototype simulation.
    """

    # -----------------------------------
    # Validate user decision
    # -----------------------------------

    if user_decision is None:

        return {
            "status": "INVALID_RESPONSE",
            "action": "ASK_AGAIN",
            "message": "Please provide YES or NO."
        }

    decision = str(user_decision).strip().upper()

    # -----------------------------------
    # User confirms refill
    # -----------------------------------

    if decision == "YES":

        return {
            "status": "CONFIRMED",
            "action": "PROCEED_TO_ORDER",
            "message": "User confirmed the refill request."
        }

    # -----------------------------------
    # User declines refill
    # -----------------------------------

    elif decision == "NO":

        return {
            "status": "CANCELLED",
            "action": "STOP_WORKFLOW",
            "message": "User declined the refill request."
        }

    # -----------------------------------
    # Invalid response
    # -----------------------------------

    else:

        return {
            "status": "INVALID_RESPONSE",
            "action": "ASK_AGAIN",
            "message": "Please provide YES or NO."
        }


# -----------------------------------
# DIRECT TEST
# -----------------------------------

if __name__ == "__main__":

    result = user_confirmation("YES")

    print("\n--- USER CONFIRMATION RESULT ---")

    print(result)
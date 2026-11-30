
from flask import Flask, request, jsonify, send_from_directory
import os
from datetime import datetime, date, timedelta
import math

from Database.database_functions import (
    get_user,
    get_user_prescriptions,
    get_prescription_medicines,
    check_inventory,
    get_refill_information,
    check_medicine_availability,
    get_complete_refill_information,
    create_refill_order,
    process_refill_order,
    add_prescription,
    add_medicine,
    add_refill_record,
    update_refill_information,
    connect_database,
)

from Agents.prescription_agent import prescription_agent
from Agents.policy_agent import policy_agent
from Agents.refill_agent import refill_agent
from Agents.notification_order_agent import notification_order_agent
from Agents.orchestrator import run_orchestrator


# ============================================================
# APP SETUP
# ============================================================

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def user_to_dict(user):
    """
    Convert database user tuple into a frontend-friendly object.

    Expected order:
    user_id, name, phone, email
    """

    if user is None:
        return None

    if isinstance(user, dict):
        return user

    if isinstance(user, (tuple, list)):
        result = {}

        if len(user) > 0:
            result["user_id"] = user[0]

        if len(user) > 1:
            result["name"] = user[1]

        if len(user) > 2:
            result["phone"] = user[2]

        if len(user) > 3:
            result["email"] = user[3]

        return result

    return {"user_id": user}


def get_request_json():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return None

    return data


# ============================================================
# REFILL HELPERS
# ============================================================

def doses_per_day(frequency):

    text = str(frequency or "").strip().lower()

    if "four times daily" in text or "4 times daily" in text:
        return 4

    if "three times daily" in text or "3 times daily" in text:
        return 3

    if "twice daily" in text or "2 times daily" in text:
        return 2

    if (
        "once daily" in text
        or "1 time daily" in text
        or text == "daily"
    ):
        return 1

    return None


def create_refill_tracking(
    user_id,
    prescription_id,
    prescription_date,
    expiry_date,
    medicine_rows
):
    """
    Create individual refill tracking for every medicine.

    Run-out dates are calculated from each medicine's
    quantity and frequency, not prescription expiry.
    """

    created = []

    start_date = date.fromisoformat(prescription_date)

    for row in medicine_rows:

        doses = doses_per_day(row.get("frequency"))

        quantity = int(row.get("quantity", 0))

        if doses is None or quantity <= 0:
            continue

        days_supply = math.ceil(quantity / doses)

        last_supply_date = (
            start_date + timedelta(days=days_supply - 1)
        )

        refill_id = add_refill_record(
            user_id,
            row["medicine_id"],
            0,
            quantity,
            last_supply_date.isoformat(),
            "NOT DUE"
        )

        created.append({
            "refill_id": refill_id,
            "medicine_id": row["medicine_id"],
            "medicine_name": row["medicine_name"],
            "quantity": quantity,
            "quantity_used": 0,
            "remaining_quantity": quantity,
            "estimated_remaining_quantity": quantity,
            "days_supply": days_supply,
            "refill_due_date": last_supply_date.isoformat(),
            "status": "NOT DUE"
        })

    return created


# ============================================================
# HOME
# ============================================================

@app.route("/", methods=["GET"])
def home():

    return send_from_directory("frontend", "index.html")


# ============================================================
# SERVE FRONTEND
# ============================================================

@app.route("/frontend/<path:filename>", methods=["GET"])
def serve_frontend(filename):

    return send_from_directory("frontend", filename)


# ============================================================
# LOGIN
# ============================================================

@app.route("/login", methods=["POST"])
def login():

    data = get_request_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "JSON data is required"
        }), 400

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()

    if not name and not email:
        return jsonify({
            "success": False,
            "message": "Enter a name or email"
        }), 400

    user = None

    if email:

        for user_id in range(1, 101):

            candidate = get_user(user_id)

            if candidate is None:
                continue

            candidate_data = user_to_dict(candidate)

            if (
                str(candidate_data.get("email", "")).strip().lower()
                == email.lower()
            ):
                user = candidate
                break

    else:

        for user_id in range(1, 101):

            candidate = get_user(user_id)

            if candidate is None:
                continue

            candidate_data = user_to_dict(candidate)

            if (
                str(candidate_data.get("name", "")).strip().lower()
                == name.lower()
            ):
                user = candidate
                break

    if user is None:

        return jsonify({
            "success": False,
            "message": "User was not found"
        }), 404

    return jsonify({
        "success": True,
        "message": "Login successful",
        "user": user_to_dict(user)
    })


# ============================================================
# GET USER
# ============================================================

@app.route("/users/<int:user_id>", methods=["GET"])
def get_user_route(user_id):

    user = get_user(user_id)

    if user is None:
        return jsonify({
            "success": False,
            "message": "User not found"
        }), 404

    return jsonify({
        "success": True,
        "user": user_to_dict(user)
    })


# ============================================================
# GET USER PRESCRIPTIONS
# ============================================================

@app.route("/users/<int:user_id>/prescriptions", methods=["GET"])
def get_user_prescriptions_route(user_id):

    if get_user(user_id) is None:
        return jsonify({
            "success": False,
            "message": "User not found"
        }), 404

    prescriptions = get_user_prescriptions(user_id)

    return jsonify({
        "success": True,
        "prescriptions": prescriptions
    })


# ============================================================
# GET PRESCRIPTION MEDICINES
# ============================================================

@app.route(
    "/prescriptions/<int:prescription_id>/medicines",
    methods=["GET"]
)
def get_prescription_medicines_route(prescription_id):

    medicines = get_prescription_medicines(prescription_id)

    return jsonify({
        "success": True,
        "medicines": medicines
    })


# ============================================================
# CHECK INVENTORY
# ============================================================

@app.route("/inventory/<medicine_name>", methods=["GET"])
def inventory_route(medicine_name):

    result = check_inventory(medicine_name)

    return jsonify({
        "success": True,
        "inventory": result
    })


# ============================================================
# CHECK MEDICINE AVAILABILITY
# ============================================================

@app.route(
    "/medicine-availability/<medicine_name>",
    methods=["GET"]
)
def medicine_availability_route(medicine_name):

    result = check_medicine_availability(medicine_name)

    return jsonify({
        "success": True,
        "availability": result
    })


# ============================================================
# GET USER REFILL INFORMATION
# ============================================================

@app.route("/users/<int:user_id>/refills", methods=["GET"])
def refill_information_route(user_id):

    if get_user(user_id) is None:
        return jsonify({
            "success": False,
            "message": "User not found"
        }), 404

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS refill_orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            medicine_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            order_date TEXT,
            status TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id)
        )
    """)

    cursor.execute(
        """
        SELECT
            p.prescription_id,
            p.verification_status,
            p.expiry_date,

            m.medicine_id,
            m.medicine_name,
            m.quantity,
            m.dosage,
            m.frequency,

            r.refill_id,
            r.quantity_used,
            r.remaining_quantity,
            r.refill_due_date,
            r.status,

            COALESCE(i.price, 0),

            (
                SELECT COUNT(*)
                FROM refill_orders o
                WHERE o.user_id = p.user_id
                  AND o.medicine_id = m.medicine_id
            ) AS ordered_count

        FROM prescriptions p

        JOIN medicines m
            ON p.prescription_id = m.prescription_id

        LEFT JOIN refill_records r
            ON r.refill_id = (
                SELECT MAX(rr.refill_id)
                FROM refill_records rr
                WHERE rr.medicine_id = m.medicine_id
                  AND rr.user_id = p.user_id
            )

        LEFT JOIN pharmacy_inventory i
            ON i.medicine_name = m.medicine_name

        WHERE p.user_id = ?

          AND p.prescription_id = (
              SELECT MAX(p2.prescription_id)
              FROM prescriptions p2
              WHERE p2.user_id = p.user_id
          )

        ORDER BY m.medicine_id
        """,
        (user_id,)
    )

    rows = cursor.fetchall()

    connection.close()

    today = date.today()

    result = []

    for row in rows:

        (
            pid,
            verification,
            expiry,
            mid,
            name,
            quantity,
            dosage,
            frequency,
            rid,
            used,
            remaining,
            due,
            old_status,
            price,
            ordered_count
        ) = row

        days_until_due = None

        if due:

            try:
                days_until_due = (
                    date.fromisoformat(due) - today
                ).days

            except (ValueError, TypeError):
                days_until_due = None

        # An existing order is recognised regardless
        # of whether its status is PENDING or CONFIRMED.

        if ordered_count > 0:

            status = "ORDERED"

        elif due is None:

            status = "NO REFILL TRACKING"

        elif remaining is not None and int(remaining) <= 0:

            status = "OVERDUE"

        elif days_until_due is not None and days_until_due < 0:

            status = "OVERDUE"

        elif days_until_due is not None and days_until_due == 0:

            status = "DUE SOON"

        else:

            status = "NOT DUE"

        result.append({

            "prescription_id": pid,

            "prescription_verified": (
                str(verification or "").upper() == "VERIFIED"
            ),

            "verification_status": verification,

            "expiry_date": expiry,

            "medicine_id": mid,

            "medicine_name": name,

            "quantity": quantity,

            "dosage": dosage,

            "frequency": frequency,

            "refill_id": rid,

            "quantity_used": used,

            "remaining_quantity": remaining,

            "refill_due_date": due,

            "days_until_due": days_until_due,

            "status": status,

            "price_per_unit": price,

            "is_ordered": bool(ordered_count)

        })

    return jsonify({
        "success": True,
        "refill_information": result
    })


# ============================================================
# REFILL ORDER HISTORY
# ============================================================

@app.route(
    "/users/<int:user_id>/refill-orders",
    methods=["GET"]
)
def refill_order_history_route(user_id):

    if get_user(user_id) is None:
        return jsonify({
            "success": False,
            "message": "User not found"
        }), 404

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS refill_orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            medicine_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            order_date TEXT,
            status TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id)
        )
    """)

    cursor.execute(
        """
        SELECT
            o.order_id,
            m.medicine_name,
            o.quantity,
            o.order_date,
            o.status,
            i.price,
            (o.quantity * COALESCE(i.price, 0)) AS total_price

        FROM refill_orders o

        JOIN medicines m
            ON m.medicine_id = o.medicine_id

        LEFT JOIN pharmacy_inventory i
            ON i.medicine_name = m.medicine_name

        WHERE o.user_id = ?

        ORDER BY o.order_id DESC
        """,
        (user_id,)
    )

    rows = cursor.fetchall()

    connection.close()

    orders = [

        {
            "order_id": r[0],
            "medicine_name": r[1],
            "quantity": r[2],
            "order_date": r[3],
            "status": r[4],
            "price_per_unit": r[5],
            "total_price": r[6]
        }

        for r in rows

    ]

    return jsonify({
        "success": True,
        "orders": orders
    })


# ============================================================
# GET COMPLETE REFILL INFORMATION
# ============================================================

@app.route(
    "/users/<int:user_id>/complete-refill-information",
    methods=["GET"]
)
def complete_refill_information_route(user_id):

    if get_user(user_id) is None:
        return jsonify({
            "success": False,
            "message": "User not found"
        }), 404

    result = get_complete_refill_information(user_id)

    return jsonify({
        "success": True,
        "complete_refill_information": result
    })


# ============================================================
# UPLOAD PRESCRIPTION
# ============================================================

@app.route("/upload-prescription", methods=["POST"])
def upload_prescription():

    user_id = request.form.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "user_id is required"
        }), 400

    try:
        user_id = int(user_id)

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "user_id must be a number"
        }), 400

    user = get_user(user_id)

    if user is None:
        return jsonify({
            "success": False,
            "message": "User not found"
        }), 404

    prescription_date = request.form.get("prescription_date")
    expiry_date = request.form.get("expiry_date")

    if not prescription_date or not expiry_date:
        return jsonify({
            "success": False,
            "message": "prescription_date and expiry_date are required"
        }), 400

    try:

        date.fromisoformat(prescription_date)
        date.fromisoformat(expiry_date)

    except ValueError:

        return jsonify({
            "success": False,
            "message": "Please enter valid prescription and expiry dates"
        }), 400

    if "prescription" not in request.files:
        return jsonify({
            "success": False,
            "message": "Please upload a prescription image"
        }), 400

    file = request.files["prescription"]

    if not file or file.filename == "":
        return jsonify({
            "success": False,
            "message": "No file selected"
        }), 400

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    original_name = file.filename

    extension = os.path.splitext(original_name)[1].lower()

    allowed_extensions = {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp"
    }

    if extension not in allowed_extensions:
        return jsonify({
            "success": False,
            "message": "Please upload a PNG, JPG, JPEG, or WEBP image"
        }), 400

    filename = (
        f"prescription_{user_id}_{timestamp}{extension}"
    )

    file_path = os.path.join(
        UPLOAD_FOLDER,
        filename
    )

    file.save(file_path)

    # STEP 1: PRESCRIPTION AGENT

    prescription_result = prescription_agent(file_path)

    if prescription_result.get("status") != "EXTRACTED":

        return jsonify({
            "success": False,
            "message": "Prescription could not be extracted successfully",
            "prescription_agent_result": prescription_result,
            "saved_image": file_path
        }), 400

    medicines = prescription_result.get("medicines", [])

    if not medicines:

        return jsonify({
            "success": False,
            "message": "No medicines were extracted from the prescription",
            "prescription_agent_result": prescription_result,
            "saved_image": file_path
        }), 400

    # STEP 2: CREATE PRESCRIPTION

    try:

        prescription_id = add_prescription(
            user_id,
            prescription_date,
            expiry_date
        )

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Could not save prescription: {str(e)}",
            "prescription_agent_result": prescription_result,
            "saved_image": file_path
        }), 500

    # STEP 3: ADD MEDICINES

    added_medicines = []

    try:

        for medicine in medicines:

            medicine_name = medicine.get("medicine_name")
            quantity = medicine.get("quantity")
            dosage = medicine.get("dosage")
            frequency = medicine.get("frequency")

            if (
                not medicine_name
                or not quantity
                or not dosage
                or not frequency
            ):
                continue

            medicine_id = add_medicine(
                prescription_id,
                medicine_name,
                quantity,
                dosage,
                frequency
            )

            added_medicines.append({

                "medicine_id": medicine_id,

                "medicine_name": medicine_name,

                "quantity": quantity,

                "dosage": dosage,

                "frequency": frequency

            })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Could not save extracted medicines: {str(e)}",
            "prescription_id": prescription_id,
            "prescription_agent_result": prescription_result,
            "saved_image": file_path
        }), 500

    if not added_medicines:

        return jsonify({
            "success": False,
            "message": "No valid medicines could be saved",
            "prescription_id": prescription_id,
            "prescription_agent_result": prescription_result,
            "saved_image": file_path
        }), 400

    # STEP 4: CREATE REFILL TRACKING

    try:

        refill_records_created = create_refill_tracking(
            user_id,
            prescription_id,
            prescription_date,
            expiry_date,
            added_medicines
        )

    except Exception as e:

        return jsonify({
            "success": False,
            "message": (
                "Prescription and medicines were saved, "
                "but refill tracking could not be created: "
                + str(e)
            ),
            "prescription_id": prescription_id,
            "prescription_agent_result": prescription_result,
            "medicines_added_to_database": added_medicines
        }), 500

    # STEP 5: POLICY AGENT

    try:

        policy_result = policy_agent(prescription_result)

    except Exception as e:

        policy_result = {
            "status": "NEEDS_REVIEW",
            "message": f"Policy Agent could not complete: {str(e)}"
        }

    # FINAL RESPONSE

    user_data = user_to_dict(user)

    return jsonify({

        "success": True,

        "message": "Prescription uploaded and stored successfully",

        "user": user_data,

        "prescription": {

            "prescription_id": prescription_id,

            "prescription_date": prescription_date,

            "expiry_date": expiry_date,

            "verification_status": "PENDING"

        },

        "saved_image": file_path,

        "prescription_agent_result": prescription_result,

        "medicines_added_to_database": added_medicines,

        "refill_records_created": refill_records_created,

        "policy_agent_result": policy_result

    })


# ============================================================
# UPDATE MEDICINE USAGE
# ============================================================

@app.route(
    "/update-medicine-usage",
    methods=["POST"]
)
def update_medicine_usage_route():

    data = get_request_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "JSON data is required"
        }), 400

    required_fields = [
        "user_id",
        "medicine_id",
        "refill_id",
        "quantity_used",
        "remaining_quantity",
        "refill_due_date"
    ]

    for field in required_fields:

        if field not in data:
            return jsonify({
                "success": False,
                "message": f"{field} is required"
            }), 400

    try:

        result = update_refill_information(
            data["refill_id"],
            data["quantity_used"],
            data["remaining_quantity"],
            data["refill_due_date"],
            data.get("status", "NOT DUE")
        )

        return jsonify({
            "success": True,
            "message": "Medicine usage information updated successfully",
            "refill_information": result
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Could not update refill information: {str(e)}"
        }), 500


# ============================================================
# DEMO: PHARMACIST VERIFICATION
# ============================================================

@app.route(
    "/verify-prescription/<int:prescription_id>",
    methods=["POST"]
)
def verify_prescription_route(prescription_id):

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT prescription_id
        FROM prescriptions
        WHERE prescription_id = ?
        """,
        (prescription_id,)
    )

    if cursor.fetchone() is None:

        connection.close()

        return jsonify({
            "success": False,
            "message": "Prescription not found"
        }), 404

    cursor.execute(
        """
        UPDATE prescriptions
        SET verification_status = 'VERIFIED'
        WHERE prescription_id = ?
        """,
        (prescription_id,)
    )

    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "Prescription verified by pharmacist (demo)."
    })


# ============================================================
# DEMO: SIMULATE MEDICINE USAGE
# ============================================================

@app.route(
    "/simulate-medicine-usage",
    methods=["POST"]
)
def simulate_medicine_usage_route():

    data = get_request_json()

    if not data or "refill_id" not in data:
        return jsonify({
            "success": False,
            "message": "refill_id is required"
        }), 400

    try:

        refill_id = int(data["refill_id"])

        requested_used = int(
            data.get("quantity_used", 0)
        )

    except (TypeError, ValueError):

        return jsonify({
            "success": False,
            "message": "Invalid usage values"
        }), 400

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            r.quantity_used,
            m.quantity
        FROM refill_records r
        JOIN medicines m
            ON r.medicine_id = m.medicine_id
        WHERE r.refill_id = ?
        """,
        (refill_id,)
    )

    row = cursor.fetchone()

    connection.close()

    if row is None:
        return jsonify({
            "success": False,
            "message": "Refill record not found"
        }), 404

    old_used, prescribed_quantity = row

    new_used = min(
        prescribed_quantity,
        max(old_used or 0, requested_used)
    )

    new_remaining = max(
        0,
        prescribed_quantity - new_used
    )

    status = (
        "DUE SOON"
        if new_remaining <= max(
            1,
            round(prescribed_quantity * 0.10)
        )
        else "NOT DUE"
    )

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute(
        """
        UPDATE refill_records
        SET
            quantity_used = ?,
            remaining_quantity = ?,
            status = ?
        WHERE refill_id = ?
        """,
        (
            new_used,
            new_remaining,
            status,
            refill_id
        )
    )

    connection.commit()
    connection.close()

    return jsonify({

        "success": True,

        "message": "Demo medicine usage updated.",

        "refill": {

            "refill_id": refill_id,

            "quantity_used": new_used,

            "remaining_quantity": new_remaining,

            "status": status

        }

    })


# ============================================================
# REFILL AGENT
# ============================================================

@app.route(
    "/users/<int:user_id>/refill-agent",
    methods=["GET"]
)
def refill_agent_route(user_id):

    if get_user(user_id) is None:
        return jsonify({
            "success": False,
            "message": "User not found"
        }), 404

    try:

        result = refill_agent(user_id)

        return jsonify({
            "success": True,
            "refill_agent_result": result
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Refill Agent failed: {str(e)}"
        }), 500


# ============================================================
# CREATE REFILL ORDER
# ============================================================

@app.route(
    "/refill-orders",
    methods=["POST"]
)
def create_refill_order_route():

    data = get_request_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "JSON data is required"
        }), 400

    required_fields = [
        "user_id",
        "medicine_id",
        "quantity",
        "order_date",
        "status"
    ]

    for field in required_fields:

        if field not in data:
            return jsonify({
                "success": False,
                "message": f"{field} is required"
            }), 400

    try:

        result = create_refill_order(
            data["user_id"],
            data["medicine_id"],
            data["quantity"],
            data["order_date"],
            data["status"]
        )

        return jsonify({
            "success": True,
            "refill_order": result
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Could not create refill order: {str(e)}"
        }), 500


# ============================================================
# PROCESS REFILL
# ============================================================

@app.route("/process-refill", methods=["POST"])
def process_refill_route():

    data = get_request_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "JSON data is required"
        }), 400

    required = [
        "user_id",
        "medicine_id",
        "quantity",
        "order_date"
    ]

    for field in required:

        if field not in data:
            return jsonify({
                "success": False,
                "message": f"{field} is required"
            }), 400

    try:

        user_id = int(data["user_id"])

        medicine_id = int(data["medicine_id"])

        quantity = int(data["quantity"])

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero")

        result = process_refill_order(
            user_id,
            medicine_id,
            quantity,
            data["order_date"]
        )

        if not result.get("success"):

            return jsonify({
                "success": False,
                "process_refill_result": result,
                "message": result.get(
                    "message",
                    "Refill could not be processed"
                )
            }), 400

        return jsonify({

            "success": True,

            "message": "Demo payment confirmed. Refill order placed.",

            "payment_mode": "SIMULATED - NO REAL PAYMENT",

            "process_refill_result": result

        })

    except (TypeError, ValueError) as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 400

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Could not process refill: {str(e)}"
        }), 500


# ============================================================
# NOTIFICATION + ORDER AGENT
# ============================================================

@app.route(
    "/notification-order",
    methods=["POST"]
)
def notification_order_route():

    data = get_request_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "JSON data is required"
        }), 400

    required_fields = [
        "user_id",
        "medicine_id",
        "medicine_name",
        "quantity"
    ]

    for field in required_fields:

        if field not in data:
            return jsonify({
                "success": False,
                "message": f"{field} is required"
            }), 400

    try:

        result = notification_order_agent(
            user_id=data["user_id"],
            medicine_id=data["medicine_id"],
            medicine_name=data["medicine_name"],
            quantity=data["quantity"],
            prescription_verified=data.get(
                "prescription_verified",
                False
            )
        )

        return jsonify({
            "success": True,
            "notification_order_agent_result": result
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Notification/Order Agent failed: {str(e)}"
        }), 500


# ============================================================
# COMPLETE REFILL WORKFLOW
# ============================================================

@app.route(
    "/run-refill-workflow",
    methods=["POST"]
)
def run_refill_workflow_route():

    data = get_request_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "JSON data is required"
        }), 400

    required_fields = [
        "user_id",
        "prescription_id",
        "prescription_image_path",
        "pharmacist_decision",
        "user_decision"
    ]

    for field in required_fields:

        if field not in data:
            return jsonify({
                "success": False,
                "message": f"{field} is required"
            }), 400

    try:

        result = run_orchestrator(
            user_id=data["user_id"],
            prescription_id=data["prescription_id"],
            prescription_image_path=data["prescription_image_path"],
            pharmacist_decision=data["pharmacist_decision"],
            user_decision=data["user_decision"]
        )

        return jsonify({
            "success": True,
            "workflow_result": result
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": f"Complete refill workflow failed: {str(e)}"
        }), 500


# ============================================================
# RUN FLASK
# ============================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )

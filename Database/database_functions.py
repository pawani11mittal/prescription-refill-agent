
import sqlite3


# ============================================================
# CONNECT TO DATABASE
# ============================================================

def connect_database():
    return sqlite3.connect("pharmacy.db")


# ============================================================
# CREATE REFILL ORDERS TABLE
# ============================================================

def create_refill_orders_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS refill_orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            medicine_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            order_date TEXT,
            status TEXT,
            FOREIGN KEY (user_id)
                REFERENCES users(user_id),
            FOREIGN KEY (medicine_id)
                REFERENCES medicines(medicine_id)
        )
    """)


# ============================================================
# 1. GET USER
# ============================================================

def get_user(user_id):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM users
        WHERE user_id = ?
    """, (user_id,))

    user = cursor.fetchone()

    connection.close()

    return user


# ============================================================
# 2. GET USER'S PRESCRIPTIONS
# ============================================================

def get_user_prescriptions(user_id):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM prescriptions
        WHERE user_id = ?
    """, (user_id,))

    prescriptions = cursor.fetchall()

    connection.close()

    return prescriptions


# ============================================================
# 3. GET MEDICINES
# ============================================================

def get_prescription_medicines(prescription_id):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM medicines
        WHERE prescription_id = ?
    """, (prescription_id,))

    medicines = cursor.fetchall()

    connection.close()

    return medicines


# ============================================================
# 4. CHECK PHARMACY INVENTORY
# ============================================================

def check_inventory(medicine_name):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM pharmacy_inventory
        WHERE medicine_name = ?
    """, (medicine_name,))

    medicine = cursor.fetchone()

    connection.close()

    return medicine


# ============================================================
# 5. GET REFILL INFORMATION
# ============================================================

def get_refill_information(user_id):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM refill_records
        WHERE user_id = ?
    """, (user_id,))

    refills = cursor.fetchall()

    connection.close()

    return refills


# ============================================================
# 6. ADD NEW USER
# ============================================================

def add_user(name, phone, email):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO users
        (name, phone, email)
        VALUES (?, ?, ?)
    """, (name, phone, email))

    connection.commit()

    new_user_id = cursor.lastrowid

    connection.close()

    return new_user_id


# ============================================================
# 7. ADD NEW PRESCRIPTION
# ============================================================

def add_prescription(user_id, prescription_date, expiry_date):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO prescriptions
        (
            user_id,
            prescription_date,
            expiry_date,
            verification_status
        )
        VALUES (?, ?, ?, ?)
    """, (
        user_id,
        prescription_date,
        expiry_date,
        "PENDING"
    ))

    connection.commit()

    new_prescription_id = cursor.lastrowid

    connection.close()

    return new_prescription_id


# ============================================================
# 8. ADD NEW MEDICINE
# ============================================================

def add_medicine(
    prescription_id,
    medicine_name,
    quantity,
    dosage,
    frequency
):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO medicines
        (
            prescription_id,
            medicine_name,
            quantity,
            dosage,
            frequency
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        prescription_id,
        medicine_name,
        quantity,
        dosage,
        frequency
    ))

    connection.commit()

    new_medicine_id = cursor.lastrowid

    connection.close()

    return new_medicine_id


# ============================================================
# 9. UPDATE PRESCRIPTION STATUS
# ============================================================

def update_prescription_status(prescription_id, status):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE prescriptions
        SET verification_status = ?
        WHERE prescription_id = ?
    """, (status, prescription_id))

    connection.commit()

    connection.close()

    return True


# ============================================================
# 10. UPDATE PHARMACY STOCK
# ============================================================

def update_inventory_stock(medicine_name, quantity):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE pharmacy_inventory
        SET stock_quantity = stock_quantity - ?
        WHERE medicine_name = ?
    """, (quantity, medicine_name))

    connection.commit()

    connection.close()

    return True


# ============================================================
# 11. ADD REFILL RECORD
# ============================================================

def add_refill_record(
    user_id,
    medicine_id,
    quantity_used,
    remaining_quantity,
    refill_due_date,
    status
):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO refill_records
        (
            user_id,
            medicine_id,
            quantity_used,
            remaining_quantity,
            refill_due_date,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        medicine_id,
        quantity_used,
        remaining_quantity,
        refill_due_date,
        status
    ))

    connection.commit()

    new_refill_id = cursor.lastrowid

    connection.close()

    return new_refill_id


# ============================================================
# 12. UPDATE REFILL INFORMATION
# ============================================================

def update_refill_information(
    refill_id,
    quantity_used,
    remaining_quantity,
    refill_due_date,
    status
):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE refill_records
        SET
            quantity_used = ?,
            remaining_quantity = ?,
            refill_due_date = ?,
            status = ?
        WHERE refill_id = ?
    """, (
        quantity_used,
        remaining_quantity,
        refill_due_date,
        status,
        refill_id
    ))

    connection.commit()

    connection.close()

    return True


# ============================================================
# 13. CHECK MEDICINE AVAILABILITY
# ============================================================

def check_medicine_availability(medicine_name):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            medicine_name,
            stock_quantity,
            price,
            availability
        FROM pharmacy_inventory
        WHERE medicine_name = ?
    """, (medicine_name,))

    medicine = cursor.fetchone()

    connection.close()

    if medicine is None:
        return {
            "available": False,
            "stock": 0,
            "price": None
        }

    return {
        "available": medicine[1] > 0,
        "stock": medicine[1],
        "price": medicine[2]
    }


# ============================================================
# 14. CREATE MOCK REFILL ORDER
# ============================================================

def create_refill_order(
    user_id,
    medicine_id,
    quantity,
    order_date,
    status
):
    connection = connect_database()
    cursor = connection.cursor()

    create_refill_orders_table(cursor)

    cursor.execute("""
        INSERT INTO refill_orders
        (
            user_id,
            medicine_id,
            quantity,
            order_date,
            status
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        user_id,
        medicine_id,
        quantity,
        order_date,
        status
    ))

    connection.commit()

    new_order_id = cursor.lastrowid

    connection.close()

    return new_order_id


# ============================================================
# 15. GET COMPLETE MEDICINE REFILL INFORMATION
# ============================================================

def get_complete_refill_information(user_id):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            u.name,
            m.medicine_name,
            m.quantity,
            m.dosage,
            m.frequency,
            r.quantity_used,
            r.remaining_quantity,
            r.refill_due_date,
            r.status,
            m.medicine_id
        FROM users u
        JOIN prescriptions p
            ON u.user_id = p.user_id
        JOIN medicines m
            ON p.prescription_id = m.prescription_id
        LEFT JOIN refill_records r
            ON m.medicine_id = r.medicine_id
            AND r.user_id = u.user_id
        WHERE u.user_id = ?
    """, (user_id,))

    information = cursor.fetchall()

    connection.close()

    return information


# ============================================================
# 16. GET ALREADY ORDERED MEDICINE IDS
# ============================================================

def get_ordered_medicine_ids(user_id, prescription_id=None):
    connection = connect_database()
    cursor = connection.cursor()

    create_refill_orders_table(cursor)

    if prescription_id is None:
        cursor.execute("""
            SELECT DISTINCT medicine_id
            FROM refill_orders
            WHERE user_id = ?
        """, (user_id,))
    else:
        cursor.execute("""
            SELECT DISTINCT o.medicine_id
            FROM refill_orders o
            JOIN medicines m
                ON o.medicine_id = m.medicine_id
            WHERE o.user_id = ?
            AND m.prescription_id = ?
        """, (
            user_id,
            prescription_id
        ))

    rows = cursor.fetchall()

    connection.close()

    return {row[0] for row in rows}


# ============================================================
# 17. PROCESS REFILL ORDER
# ============================================================

def process_refill_order(
    user_id,
    medicine_id,
    quantity,
    order_date
):
    connection = connect_database()
    cursor = connection.cursor()

    try:

        # ----------------------------------------------------
        # CHECK QUANTITY
        # ----------------------------------------------------

        if quantity <= 0:
            return {
                "success": False,
                "message": "Please select a valid quantity"
            }

        # ----------------------------------------------------
        # CHECK MEDICINE + PRESCRIPTION
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                p.verification_status,
                p.expiry_date,
                m.medicine_name
            FROM medicines m
            JOIN prescriptions p
                ON m.prescription_id = p.prescription_id
            WHERE m.medicine_id = ?
            AND p.user_id = ?
        """, (
            medicine_id,
            user_id
        ))

        medicine = cursor.fetchone()

        if medicine is None:
            return {
                "success": False,
                "message": "Medicine not found for this user"
            }

        verification_status = medicine[0]
        expiry_date = medicine[1]
        medicine_name = medicine[2]

        # ----------------------------------------------------
        # CHECK PRESCRIPTION VERIFICATION
        # ----------------------------------------------------

        if verification_status != "VERIFIED":
            return {
                "success": False,
                "message": "Prescription is not verified"
            }

        # ----------------------------------------------------
        # CHECK PRESCRIPTION EXPIRY
        # ----------------------------------------------------

        from datetime import date

        if not expiry_date:
            return {
                "success": False,
                "message": "Prescription expiry date is missing"
            }

        today = date.today()
        expiry = date.fromisoformat(expiry_date)

        if today > expiry:
            return {
                "success": False,
                "message": (
                    "Prescription has expired. "
                    "Refill order cannot be created."
                ),
                "expiry_date": expiry_date
            }

        # ----------------------------------------------------
        # CHECK PHARMACY STOCK
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                stock_quantity,
                price
            FROM pharmacy_inventory
            WHERE medicine_name = ?
        """, (medicine_name,))

        inventory = cursor.fetchone()

        if inventory is None:
            return {
                "success": False,
                "message": (
                    "Medicine not available "
                    "in pharmacy inventory"
                )
            }

        stock_quantity = inventory[0]
        price = inventory[1]

        # ----------------------------------------------------
        # CHECK WHETHER ENOUGH STOCK EXISTS
        # ----------------------------------------------------

        if stock_quantity < quantity:
            return {
                "success": False,
                "message": "Insufficient medicine stock",
                "available_stock": stock_quantity
            }

        # ----------------------------------------------------
        # CREATE REFILL ORDER TABLE
        # ----------------------------------------------------

        create_refill_orders_table(cursor)

        # ----------------------------------------------------
        # CREATE REFILL ORDER
        # ----------------------------------------------------

        cursor.execute("""
            INSERT INTO refill_orders
            (
                user_id,
                medicine_id,
                quantity,
                order_date,
                status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id,
            medicine_id,
            quantity,
            order_date,
            "PENDING"
        ))

        order_id = cursor.lastrowid

        # ----------------------------------------------------
        # REDUCE PHARMACY INVENTORY
        # ----------------------------------------------------

        cursor.execute("""
            UPDATE pharmacy_inventory
            SET stock_quantity = stock_quantity - ?
            WHERE medicine_name = ?
        """, (
            quantity,
            medicine_name
        ))

        connection.commit()

        return {
            "success": True,
            "message": "Refill order created successfully",
            "order_id": order_id,
            "medicine_name": medicine_name,
            "quantity": quantity,
            "price_per_unit": price,
            "total_price": price * quantity,
            "status": "PENDING"
        }

    except Exception as error:
        connection.rollback()

        return {
            "success": False,
            "message": str(error)
        }

    finally:
        connection.close()


# ============================================================
# 18. GET REFILL INFORMATION BY PRESCRIPTION
# ============================================================

def get_refill_information_by_prescription(prescription_id):
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            u.name,
            m.medicine_name,
            m.quantity,
            m.dosage,
            m.frequency,
            r.quantity_used,
            r.remaining_quantity,
            r.refill_due_date,
            r.status,
            m.medicine_id
        FROM prescriptions p
        JOIN users u
            ON p.user_id = u.user_id
        JOIN medicines m
            ON p.prescription_id = m.prescription_id
        LEFT JOIN refill_records r
            ON m.medicine_id = r.medicine_id
            AND r.user_id = p.user_id
        WHERE p.prescription_id = ?
    """, (prescription_id,))

    refill_information = cursor.fetchall()

    cursor.close()
    connection.close()

    return refill_information

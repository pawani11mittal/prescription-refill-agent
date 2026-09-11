import sqlite3
from datetime import date, timedelta
import time


# ============================================================
# DEMO REFILL SETUP
# ============================================================

DB_PATH = "pharmacy.db"

USER_ID = 1

MAX_RETRIES = 10

RETRY_DELAY = 1


# ============================================================
# CONNECT TO DATABASE
# ============================================================

connection = None


try:

    print()
    print("========================================")
    print("SETTING UP DEMO REFILL")
    print("========================================")
    print()


    # --------------------------------------------------------
    # CONNECT
    # --------------------------------------------------------

    connection = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    connection.execute(
        "PRAGMA busy_timeout = 30000"
    )

    cursor = connection.cursor()


    # --------------------------------------------------------
    # FIND LATEST PRESCRIPTION
    # --------------------------------------------------------

    cursor.execute("""
        SELECT
            prescription_id,
            prescription_date,
            expiry_date,
            verification_status
        FROM prescriptions
        WHERE user_id = ?
        ORDER BY prescription_id DESC
        LIMIT 1
    """, (
        USER_ID,
    ))


    prescription = cursor.fetchone()


    if prescription is None:

        print(
            "ERROR: No prescription found for user",
            USER_ID
        )

        raise SystemExit


    prescription_id = prescription[0]

    prescription_date = prescription[1]

    expiry_date = prescription[2]

    verification_status = prescription[3]


    print(
        "Latest prescription ID:",
        prescription_id
    )

    print(
        "Prescription date:",
        prescription_date
    )

    print(
        "Expiry date:",
        expiry_date
    )

    print(
        "Current verification status:",
        verification_status
    )

    print()


    # --------------------------------------------------------
    # FIND FIRST MEDICINE
    # --------------------------------------------------------

    cursor.execute("""
        SELECT
            medicine_id,
            medicine_name,
            quantity,
            dosage,
            frequency
        FROM medicines
        WHERE prescription_id = ?
        ORDER BY medicine_id
        LIMIT 1
    """, (
        prescription_id,
    ))


    medicine = cursor.fetchone()


    if medicine is None:

        print(
            "ERROR: No medicine found for prescription",
            prescription_id
        )

        raise SystemExit


    medicine_id = medicine[0]

    medicine_name = medicine[1]

    prescribed_quantity = int(
        medicine[2]
    )

    dosage = medicine[3]

    frequency = medicine[4]


    print(
        "Medicine ID:",
        medicine_id
    )

    print(
        "Medicine:",
        medicine_name
    )

    print(
        "Quantity:",
        prescribed_quantity
    )

    print(
        "Dosage:",
        dosage
    )

    print(
        "Frequency:",
        frequency
    )

    print()


    # --------------------------------------------------------
    # DELETE OLD REFILL RECORDS
    # --------------------------------------------------------

    print(
        "Removing old refill records..."
    )


    cursor.execute("""
        DELETE FROM refill_records
        WHERE user_id = ?
        AND medicine_id = ?
    """, (
        USER_ID,
        medicine_id
    ))


    # --------------------------------------------------------
    # CREATE DUE REFILL
    # --------------------------------------------------------

    due_date = (
        date.today() -
        timedelta(days=1)
    ).isoformat()


    quantity_used = max(
        prescribed_quantity - 2,
        1
    )


    remaining_quantity = 2


    print(
        "Creating refill record..."
    )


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
        USER_ID,
        medicine_id,
        quantity_used,
        remaining_quantity,
        due_date,
        "DUE SOON"
    ))


    refill_id = cursor.lastrowid


    print(
        "Refill ID:",
        refill_id
    )

    print(
        "Quantity used:",
        quantity_used
    )

    print(
        "Remaining quantity:",
        remaining_quantity
    )

    print(
        "Refill due date:",
        due_date
    )

    print(
        "Refill status: DUE SOON"
    )

    print()


    # --------------------------------------------------------
    # CHECK PHARMACY INVENTORY
    # --------------------------------------------------------

    print(
        "Checking pharmacy inventory..."
    )


    cursor.execute("""
        SELECT
            medicine_name,
            stock_quantity,
            price,
            availability
        FROM pharmacy_inventory
        WHERE medicine_name = ?
    """, (
        medicine_name,
    ))


    inventory = cursor.fetchone()


    # --------------------------------------------------------
    # UPDATE EXISTING INVENTORY
    # --------------------------------------------------------

    if inventory is not None:

        print(
            "Medicine already exists in inventory."
        )

        print(
            "Old stock:",
            inventory[1]
        )


        cursor.execute("""
            UPDATE pharmacy_inventory
            SET
                stock_quantity = ?,
                price = ?,
                availability = ?
            WHERE medicine_name = ?
        """, (
            100,
            12.0,
            1,
            medicine_name
        ))


        print(
            "New mock stock: 100"
        )

        print(
            "Price per unit: ₹12"
        )


    # --------------------------------------------------------
    # CREATE NEW INVENTORY ITEM
    # --------------------------------------------------------

    else:

        print(
            "Medicine not found in inventory."
        )

        print(
            "Adding medicine to mock pharmacy inventory..."
        )


        cursor.execute("""
            INSERT INTO pharmacy_inventory
            (
                medicine_name,
                stock_quantity,
                price,
                availability
            )
            VALUES (?, ?, ?, ?)
        """, (
            medicine_name,
            100,
            12.0,
            1
        ))


        print(
            "Mock stock: 100"
        )

        print(
            "Price per unit: ₹12"
        )


    # --------------------------------------------------------
    # SAVE CHANGES
    # --------------------------------------------------------

    print()

    print(
        "Saving changes..."
    )


    connection.commit()


    # --------------------------------------------------------
    # VERIFY REFILL RECORD
    # --------------------------------------------------------

    cursor.execute("""
        SELECT
            refill_id,
            user_id,
            medicine_id,
            quantity_used,
            remaining_quantity,
            refill_due_date,
            status
        FROM refill_records
        WHERE refill_id = ?
    """, (
        refill_id,
    ))


    saved_refill = cursor.fetchone()


    # --------------------------------------------------------
    # VERIFY INVENTORY
    # --------------------------------------------------------

    cursor.execute("""
        SELECT
            medicine_name,
            stock_quantity,
            price,
            availability
        FROM pharmacy_inventory
        WHERE medicine_name = ?
    """, (
        medicine_name,
    ))


    saved_inventory = cursor.fetchone()


    # --------------------------------------------------------
    # FINAL OUTPUT
    # --------------------------------------------------------

    print()
    print("========================================")
    print("DEMO REFILL SETUP COMPLETE")
    print("========================================")
    print()

    print(
        "Prescription ID:",
        prescription_id
    )

    print(
        "Medicine ID:",
        medicine_id
    )

    print(
        "Medicine:",
        medicine_name
    )

    print(
        "Refill ID:",
        saved_refill[0]
    )

    print(
        "Quantity used:",
        saved_refill[3]
    )

    print(
        "Remaining quantity:",
        saved_refill[4]
    )

    print(
        "Refill due date:",
        saved_refill[5]
    )

    print(
        "Refill status:",
        saved_refill[6]
    )

    print()

    print(
        "Pharmacy stock:",
        saved_inventory[1]
    )

    print(
        "Price per unit:",
        saved_inventory[2]
    )

    print(
        "Inventory available:",
        saved_inventory[3]
    )

    print()

    print(
        "Everything is ready for the refill demo."
    )

    print()


except sqlite3.OperationalError as error:

    print()
    print("========================================")
    print("DATABASE ERROR")
    print("========================================")
    print()
    print(error)
    print()

    if "locked" in str(error).lower():

        print(
            "The database is still being used by another program."
        )

        print(
            "Close Flask/VS Code terminals using pharmacy.db"
        )

        print(
            "and run this file again."
        )


    if connection:

        try:

            connection.rollback()

        except Exception:

            pass


except Exception as error:

    print()
    print("========================================")
    print("SETUP ERROR")
    print("========================================")
    print()
    print(error)
    print()


    if connection:

        try:

            connection.rollback()

        except Exception:

            pass


finally:

    if connection:

        try:

            cursor.close()

        except Exception:

            pass


        try:

            connection.close()

        except Exception:

            pass


print()
print("Setup script finished.")
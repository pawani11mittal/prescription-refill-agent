import sqlite3

connection = sqlite3.connect("pharmacy.db")
cursor = connection.cursor()

# --------------------------------------------------
# 1. Add a new prescription for Alex Morgan
# --------------------------------------------------

cursor.execute("""
INSERT INTO prescriptions
(user_id, prescription_date, expiry_date, verification_status)
VALUES (?, ?, ?, ?)
""", (
    1,
    "2026-09-07",
    "2026-12-07",
    "PENDING"
))

prescription_id = cursor.lastrowid

# --------------------------------------------------
# 2. Add medicines extracted from the sample prescription
# --------------------------------------------------

medicines = [
    ("Amoxicillin 500mg", 20, "1 capsule", "Twice daily"),
    ("Paracetamol 500mg", 15, "1 tablet", "After food"),
    ("Vitamin D3 1000 IU", 30, "1 tablet", "Once daily")
]

for medicine_name, quantity, dosage, frequency in medicines:
    cursor.execute("""
    INSERT INTO medicines
    (prescription_id, medicine_name, quantity, dosage, frequency)
    VALUES (?, ?, ?, ?, ?)
    """, (
        prescription_id,
        medicine_name,
        quantity,
        dosage,
        frequency
    ))

# --------------------------------------------------
# 3. Add matching mock pharmacy inventory
# --------------------------------------------------

inventory = [
    ("Amoxicillin 500mg", 100, 12.00, "AVAILABLE"),
    ("Paracetamol 500mg", 100, 5.00, "AVAILABLE"),
    ("Vitamin D3 1000 IU", 50, 8.00, "AVAILABLE")
]

for medicine_name, stock, price, availability in inventory:
    cursor.execute("""
    INSERT INTO pharmacy_inventory
    (medicine_name, stock_quantity, price, availability)
    VALUES (?, ?, ?, ?)
    """, (
        medicine_name,
        stock,
        price,
        availability
    ))

connection.commit()

print("Demo prescription and medicine data added successfully!")
print("Prescription ID:", prescription_id)

# --------------------------------------------------
# 4. Display the medicines that were added
# --------------------------------------------------

cursor.execute("""
SELECT medicine_id, prescription_id, medicine_name,
       quantity, dosage, frequency
FROM medicines
WHERE prescription_id = ?
""", (prescription_id,))

print("\nMedicines added:")

for medicine in cursor.fetchall():
    print(medicine)

connection.close()
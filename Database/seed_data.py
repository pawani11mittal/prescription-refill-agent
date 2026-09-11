import sqlite3

# Connect to the database
connection = sqlite3.connect("pharmacy.db")
cursor = connection.cursor()

print("Connected to database!")


# -------------------------
# 1. ADD USERS
# -------------------------

cursor.execute("""
INSERT INTO users (name, phone, email)
VALUES (?, ?, ?)
""", ("Pawani", "9876543210", "pawani@example.com"))

cursor.execute("""
INSERT INTO users (name, phone, email)
VALUES (?, ?, ?)
""", ("Rahul", "9876501234", "rahul@example.com"))


# -------------------------
# 2. ADD PRESCRIPTIONS
# -------------------------

cursor.execute("""
INSERT INTO prescriptions
(user_id, prescription_date, expiry_date, verification_status)
VALUES (?, ?, ?, ?)
""", (1, "2026-09-01", "2026-12-01", "VERIFIED"))

cursor.execute("""
INSERT INTO prescriptions
(user_id, prescription_date, expiry_date, verification_status)
VALUES (?, ?, ?, ?)
""", (2, "2026-08-15", "2026-11-15", "PENDING"))


# -------------------------
# 3. ADD MEDICINES
# -------------------------

cursor.execute("""
INSERT INTO medicines
(prescription_id, medicine_name, quantity, dosage, frequency)
VALUES (?, ?, ?, ?, ?)
""", (1, "Medicine XYZ", 30, "1 tablet", "Once daily"))

cursor.execute("""
INSERT INTO medicines
(prescription_id, medicine_name, quantity, dosage, frequency)
VALUES (?, ?, ?, ?, ?)
""", (1, "Medicine ABC", 60, "1 tablet", "Twice daily"))

cursor.execute("""
INSERT INTO medicines
(prescription_id, medicine_name, quantity, dosage, frequency)
VALUES (?, ?, ?, ?, ?)
""", (2, "Medicine PQR", 20, "1 tablet", "Once daily"))


# -------------------------
# 4. ADD PHARMACY INVENTORY
# -------------------------

cursor.execute("""
INSERT INTO pharmacy_inventory
(medicine_name, stock_quantity, price, availability)
VALUES (?, ?, ?, ?)
""", ("Medicine XYZ", 500, 10.50, "AVAILABLE"))

cursor.execute("""
INSERT INTO pharmacy_inventory
(medicine_name, stock_quantity, price, availability)
VALUES (?, ?, ?, ?)
""", ("Medicine ABC", 200, 8.75, "AVAILABLE"))

cursor.execute("""
INSERT INTO pharmacy_inventory
(medicine_name, stock_quantity, price, availability)
VALUES (?, ?, ?, ?)
""", ("Medicine PQR", 0, 12.00, "OUT OF STOCK"))

cursor.execute("""
INSERT INTO pharmacy_inventory
(medicine_name, stock_quantity, price, availability)
VALUES (?, ?, ?, ?)
""", ("Medicine LMN", 100, 15.00, "AVAILABLE"))


# -------------------------
# 5. ADD REFILL RECORDS
# -------------------------

cursor.execute("""
INSERT INTO refill_records
(user_id, medicine_id, quantity_used, remaining_quantity,
refill_due_date, status)
VALUES (?, ?, ?, ?, ?, ?)
""", (1, 1, 25, 5, "2026-09-10", "DUE SOON"))

cursor.execute("""
INSERT INTO refill_records
(user_id, medicine_id, quantity_used, remaining_quantity,
refill_due_date, status)
VALUES (?, ?, ?, ?, ?, ?)
""", (1, 2, 30, 30, "2026-09-15", "NOT DUE"))


# Save everything
connection.commit()

print("Mock data added successfully!")

# Close database
connection.close()
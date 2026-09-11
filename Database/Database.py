import sqlite3

# Connect to the database
connection = sqlite3.connect("pharmacy.db")

# Create a cursor
cursor = connection.cursor()

print("Database connected successfully!")


# 1. USERS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT,
    email TEXT
)
""")


# 2. PRESCRIPTIONS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS prescriptions (
    prescription_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    prescription_date TEXT,
    expiry_date TEXT,
    verification_status TEXT DEFAULT 'PENDING',
    FOREIGN KEY (user_id) REFERENCES users(user_id)
)
""")


# 3. MEDICINES TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS medicines (
    medicine_id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL,
    medicine_name TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    dosage TEXT NOT NULL,
    frequency TEXT,
    FOREIGN KEY (prescription_id) REFERENCES prescriptions(prescription_id)
)
""")


# 4. PHARMACY INVENTORY TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS pharmacy_inventory (
    inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_name TEXT NOT NULL,
    stock_quantity INTEGER NOT NULL,
    price REAL,
    availability TEXT
)
""")


# 5. REFILL RECORDS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS refill_records (
    refill_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    medicine_id INTEGER NOT NULL,
    quantity_used INTEGER DEFAULT 0,
    remaining_quantity INTEGER,
    refill_due_date TEXT,
    status TEXT DEFAULT 'NOT DUE',
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id)
)
""")


# Save the changes
connection.commit()

print("All database tables created successfully!")


# Close the database
connection.close()
import sqlite3

connection = sqlite3.connect("pharmacy.db")
cursor = connection.cursor()

# Prescription 13 belongs to Alex Morgan (user_id 1)
# Medicine IDs:
# 13 = Amoxicillin 500mg
# 14 = Paracetamol 500mg
# 15 = Vitamin D3 1000 IU

refill_records = [
    (1, 13, 15, 5, "2026-09-10", "DUE SOON"),
    (1, 14, 5, 10, "2026-09-20", "NOT DUE"),
    (1, 15, 10, 20, "2026-09-25", "NOT DUE")
]

for record in refill_records:
    cursor.execute("""
    INSERT INTO refill_records
    (user_id, medicine_id, quantity_used, remaining_quantity,
     refill_due_date, status)
    VALUES (?, ?, ?, ?, ?, ?)
    """, record)

connection.commit()

print("Demo refill records added successfully!")

cursor.execute("""
SELECT *
FROM refill_records
WHERE user_id = 1
AND medicine_id IN (13, 14, 15)
""")

print("\nNew refill records:")

for record in cursor.fetchall():
    print(record)

connection.close()
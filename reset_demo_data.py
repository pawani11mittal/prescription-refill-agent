"""Reset demo prescription data without deleting pharmacy inventory or user profiles.

Run from the project root:
    python reset_demo_data.py

A timestamped backup of pharmacy.db is created before cleanup.
"""

import os
import shutil
import sqlite3
from datetime import datetime

DB_PATH = "pharmacy.db"

if not os.path.exists(DB_PATH):
    raise SystemExit("pharmacy.db was not found. Run this script from C:\\Prescription Refill Project.")

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_path = f"pharmacy_backup_before_demo_reset_{stamp}.db"
shutil.copy2(DB_PATH, backup_path)

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

# Child/transactional data only. Users and pharmacy inventory are preserved.
for table in ["refill_orders", "refill_records", "medicines", "prescriptions"]:
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
    if cursor.fetchone():
        cursor.execute(f"DELETE FROM {table}")

connection.commit()
connection.execute("VACUUM")
connection.close()

print("Demo prescription data reset successfully.")
print(f"Backup created: {backup_path}")
print("Users and pharmacy inventory were preserved.")
print("Dashboard will now show no medicines until a prescription is uploaded.")

from database_functions import connect_database

conn = connect_database()

conn.execute(
    """
    UPDATE users
    SET name = ?, email = ?
    WHERE user_id = ?
    """,
    ("Alex Morgan", "alex.morgan@example.com", 1)
)

conn.commit()
conn.close()

print("Demo user updated successfully!")
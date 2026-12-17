
import sqlite3

from app.database import DATABASE_PATH

connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

cursor.execute("PRAGMA table_info(document_versions)")

columns = [
    column[1]
    for column in cursor.fetchall()
]

if "change_report" not in columns:
    cursor.execute("""
        ALTER TABLE document_versions
        ADD COLUMN change_report TEXT
    """)

    connection.commit()
    print("Successfully added change_report column.")

else:
    print("change_report column already exists.")

connection.close()

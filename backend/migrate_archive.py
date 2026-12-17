import sqlite3

connection = sqlite3.connect("knowflow.db")

cursor = connection.cursor()

columns = cursor.execute(
    "PRAGMA table_info(documents)"
).fetchall()

column_names = [column[1] for column in columns]

if "is_archived" not in column_names:

    cursor.execute("""
        ALTER TABLE documents
        ADD COLUMN is_archived BOOLEAN NOT NULL DEFAULT 0
    """)

    connection.commit()

    print("Successfully added is_archived column.")

else:
    print("is_archived column already exists.")

connection.close()
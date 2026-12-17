import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.database import engine as cloud_engine
from app.models import User, Document, DocumentVersion

# Never accidentally migrate into the local SQLite database.
if cloud_engine.dialect.name != "postgresql":
    raise RuntimeError("DATABASE_URL is not pointing to PostgreSQL.")

models = [
    ("users", User),
    ("documents", Document),
    ("document_versions", DocumentVersion),
]

local_engine = create_engine("sqlite:///knowflow.db")

try:
    with Session(local_engine) as local_db:
        records = {}

        for table_name, model in models:
            records[table_name] = (
                local_db.query(model)
                .order_by(model.id)
                .all()
            )

        # Preserve all mapped fields, including IDs and timestamps.
        rows = {}

        for table_name, model in models:
            rows[table_name] = []

            for record in records[table_name]:
                row = {
                    column.name: getattr(record, column.name)
                    for column in model.__table__.columns
                }

                if table_name == "document_versions":
                    filename = record.stored_filename

                    if not filename or not filename.lower().endswith(".pdf"):
                        raise RuntimeError(
                            f"Invalid PDF filename for version {record.id}"
                        )

                    row["file_path"] = f"supabase:documents/{filename}"

                rows[table_name].append(row)

    with cloud_engine.begin() as connection:

        # Refuse to overwrite or duplicate cloud data.
        for table_name, _ in models:
            count = connection.execute(
                text(f'SELECT COUNT(*) FROM public."{table_name}"')
            ).scalar_one()

            if count != 0:
                raise RuntimeError(
                    f"Cloud table {table_name} already contains {count} rows. "
                    "Migration stopped without inserting anything."
                )

        # Insert in dependency order.
        for table_name, model in models:
            data = rows[table_name]

            if data:
                connection.execute(model.__table__.insert(), data)

            print(f"MIGRATED {table_name}: {len(data)} records")

        # Reset PostgreSQL sequences after inserting explicit IDs.
        for table_name, _ in models:
            connection.execute(text(
                f"""
                SELECT setval(
                    pg_get_serial_sequence('public.{table_name}', 'id'),
                    COALESCE(MAX(id), 1),
                    MAX(id) IS NOT NULL
                )
                FROM public."{table_name}"
                """
            ))

        print("--------------------------------")
        print("DATABASE MIGRATION SUCCESSFUL")

except Exception:
    print("MIGRATION FAILED. Cloud transaction rolled back.")
    raise

finally:
    local_engine.dispose()


import os
import math
from pathlib import Path

from app.database import engine


# ==========================================
# 1. SELECT VECTOR DATABASE
# ==========================================

VECTOR_STORE_BACKEND = os.getenv(
    "VECTOR_STORE_BACKEND",
    "chroma"
).lower()

COLLECTION = None

if VECTOR_STORE_BACKEND == "chroma":

    import chromadb

    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    VECTOR_DB_PATH = BASE_DIR / "storage" / "vector_db"

    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_PATH)
    )

    COLLECTION = client.get_or_create_collection(
        name="knowflow_knowledge",
        metadata={"hnsw:space": "cosine"}
    )

elif VECTOR_STORE_BACKEND == "supabase":
    # Cloud mode uses PostgreSQL and pgvector.
    pass

else:
    raise ValueError(
        f"Unsupported vector store backend: {VECTOR_STORE_BACKEND}"
    )


# ==========================================
# 2. SHARED HELPERS
# ==========================================

def _empty_results():
    return {
        "documents": [[]],
        "metadatas": [[]],
        "distances": [[]]
    }


def _validate_embedding(embedding):
    if (
        not isinstance(embedding, (list, tuple))
        or len(embedding) != 384
    ):
        raise ValueError(
            "Every embedding must contain exactly 384 dimensions."
        )

    if any(
        not isinstance(value, (int, float))
        or not math.isfinite(value)
        for value in embedding
    ):
        raise ValueError(
            "Embedding contains invalid numeric values."
        )


def _serialize_embedding(embedding):
    _validate_embedding(embedding)

    return "[" + ",".join(
        str(float(value)) for value in embedding
    ) + "]"


# ==========================================
# 3. STORE DOCUMENT CHUNKS
# ==========================================

def store_chunks(chunks, embeddings, metadata):

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Chunks and embeddings must have the same length."
        )

    if not chunks:
        return 0

    if VECTOR_STORE_BACKEND == "chroma":

        ids = []
        documents = []
        metadatas = []

        for chunk in chunks:

            chunk_id = (
                f"doc_{metadata['document_id']}"
                f"_version_{metadata['version_id']}"
                f"_chunk_{chunk['chunk_index']}"
            )

            ids.append(chunk_id)
            documents.append(chunk["content"])

            metadatas.append({
                **metadata,
                "chunk_index": chunk["chunk_index"],
                "page_number": chunk["page_number"] or 0
            })

        COLLECTION.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

        return len(ids)

    # Supabase pgvector storage

    from sqlalchemy import text

    insert_query = text("""
        INSERT INTO knowledge_chunks (
            id,
            document_id,
            version_id,
            version_number,
            title,
            department,
            status,
            chunk_index,
            page_number,
            content,
            embedding
        )
        VALUES (
            :id,
            :document_id,
            :version_id,
            :version_number,
            :title,
            :department,
            :status,
            :chunk_index,
            :page_number,
            :content,
            CAST(:embedding AS vector)
        )
        ON CONFLICT (id)
        DO UPDATE SET
            document_id = EXCLUDED.document_id,
            version_id = EXCLUDED.version_id,
            version_number = EXCLUDED.version_number,
            title = EXCLUDED.title,
            department = EXCLUDED.department,
            status = EXCLUDED.status,
            chunk_index = EXCLUDED.chunk_index,
            page_number = EXCLUDED.page_number,
            content = EXCLUDED.content,
            embedding = EXCLUDED.embedding
    """)

    rows = []

    for chunk, embedding in zip(chunks, embeddings):

        chunk_id = (
            f"doc_{metadata['document_id']}"
            f"_version_{metadata['version_id']}"
            f"_chunk_{chunk['chunk_index']}"
        )

        rows.append({
            "id": chunk_id,
            "document_id": metadata["document_id"],
            "version_id": metadata["version_id"],
            "version_number": metadata["version_number"],
            "title": metadata["title"],
            "department": metadata["department"],
            "status": metadata["status"],
            "chunk_index": chunk["chunk_index"],
            "page_number": chunk["page_number"] or 0,
            "content": chunk["content"],
            "embedding": _serialize_embedding(embedding)
        })

    with engine.begin() as connection:
        connection.execute(insert_query, rows)

    return len(rows)


# ==========================================
# 4. SEARCH LATEST APPROVED VERSIONS
# ==========================================

def search_chunks(
    query_embedding,
    limit=5,
    archived_document_ids=None
):

    if archived_document_ids is None:
        archived_document_ids = []

    if limit <= 0:
        return _empty_results()

    if VECTOR_STORE_BACKEND == "chroma":

        archived_document_ids = set(
            archived_document_ids
        )

        approved_records = COLLECTION.get(
            where={"status": "approved"},
            include=["metadatas"]
        )

        if not approved_records["ids"]:
            return _empty_results()

        latest_versions = {}

        for metadata in approved_records["metadatas"]:

            document_id = metadata["document_id"]

            if document_id in archived_document_ids:
                continue

            version_number = int(metadata["version_number"])

            if (
                document_id not in latest_versions
                or version_number > latest_versions[document_id]
            ):
                latest_versions[document_id] = version_number

        if not latest_versions:
            return _empty_results()

        results = COLLECTION.query(
            query_embeddings=[query_embedding],
            n_results=len(approved_records["ids"]),
            where={"status": "approved"},
            include=[
                "documents",
                "metadatas",
                "distances"
            ]
        )

        filtered_results = []

        for document, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ):

            document_id = metadata["document_id"]
            version_number = int(metadata["version_number"])

            if document_id in archived_document_ids:
                continue

            if version_number == latest_versions.get(document_id):
                filtered_results.append((
                    document,
                    metadata,
                    distance
                ))

        filtered_results.sort(
            key=lambda item: item[2]
        )

        filtered_results = filtered_results[:limit]

        return {
            "documents": [
                [item[0] for item in filtered_results]
            ],
            "metadatas": [
                [item[1] for item in filtered_results]
            ],
            "distances": [
                [item[2] for item in filtered_results]
            ]
        }

    # Supabase pgvector search

    from sqlalchemy import text, bindparam

    _validate_embedding(query_embedding)

    search_query = text("""
        WITH latest_approved AS (
            SELECT
                document_id,
                MAX(version_number) AS latest_version
            FROM document_versions
            WHERE status = 'approved'
            GROUP BY document_id
        )

        SELECT
            kc.content,
            kc.document_id,
            kc.version_id,
            kc.version_number,
            kc.title,
            kc.department,
            kc.status,
            kc.chunk_index,
            kc.page_number,
            kc.embedding <=> CAST(:query_embedding AS vector)
                AS distance

        FROM knowledge_chunks kc

        INNER JOIN documents d
            ON d.id = kc.document_id

        INNER JOIN latest_approved la
            ON la.document_id = kc.document_id
            AND la.latest_version = kc.version_number

        INNER JOIN document_versions dv
            ON dv.id = kc.version_id
            AND dv.document_id = kc.document_id
            AND dv.status = 'approved'

        WHERE
            kc.status = 'approved'
            AND d.is_archived = FALSE
            AND kc.document_id NOT IN :archived_ids

        ORDER BY distance ASC

        LIMIT :limit
    """).bindparams(
        bindparam("archived_ids", expanding=True)
    )

    with engine.connect() as connection:

        rows = connection.execute(
            search_query,
            {
                "query_embedding": _serialize_embedding(
                    query_embedding
                ),
                "archived_ids": list(archived_document_ids),
                "limit": limit
            }
        ).mappings().all()

    if not rows:
        return _empty_results()

    documents = []
    metadatas = []
    distances = []

    for row in rows:

        documents.append(row["content"])

        metadatas.append({
            "document_id": row["document_id"],
            "version_id": row["version_id"],
            "version_number": row["version_number"],
            "title": row["title"],
            "department": row["department"],
            "status": row["status"],
            "chunk_index": row["chunk_index"],
            "page_number": row["page_number"]
        })

        distances.append(float(row["distance"]))

    return {
        "documents": [documents],
        "metadatas": [metadatas],
        "distances": [distances]
    }


# ==========================================
# 5. DELETE PREVIOUS VERSIONS
# ==========================================

def delete_other_versions(document_id, keep_version_id):

    if VECTOR_STORE_BACKEND == "chroma":

        COLLECTION.delete(
            where={
                "$and": [
                    {"document_id": document_id},
                    {"version_id": {"$ne": keep_version_id}}
                ]
            }
        )

        return

    from sqlalchemy import text

    with engine.begin() as connection:

        connection.execute(
            text("""
                DELETE FROM knowledge_chunks
                WHERE document_id = :document_id
                  AND version_id <> :keep_version_id
            """),
            {
                "document_id": document_id,
                "keep_version_id": keep_version_id
            }
        )


# ==========================================
# 6. INSPECT KNOWLEDGE BASE
# ==========================================

def check_collection():

    if VECTOR_STORE_BACKEND == "chroma":

        print(
            "Total indexed chunks:",
            COLLECTION.count()
        )

        results = COLLECTION.get(
            include=[
                "documents",
                "metadatas"
            ]
        )

        for metadata, document in zip(
            results["metadatas"],
            results["documents"]
        ):

            print("\nMetadata:", metadata)
            print("Content:", document[:200])

        return

    from sqlalchemy import text

    with engine.connect() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM knowledge_chunks")
        ).scalar()

        print("Total indexed chunks:", count)

        results = connection.execute(
            text("""
                SELECT *
                FROM knowledge_chunks
                ORDER BY created_at DESC
                LIMIT 20
            """)
        ).mappings().all()

        for row in results:

            print("\nMetadata:", {
                "document_id": row["document_id"],
                "version_id": row["version_id"],
                "version_number": row["version_number"],
                "title": row["title"],
                "department": row["department"],
                "status": row["status"],
                "chunk_index": row["chunk_index"],
                "page_number": row["page_number"]
            })

            print("Content:", row["content"][:200])


# ==========================================
# 7. DELETE ALL CHUNKS FOR A DOCUMENT
# ==========================================

def delete_document_chunks(document_id):

    if VECTOR_STORE_BACKEND == "chroma":

        existing_chunks = COLLECTION.get(
            where={"document_id": document_id},
            include=["metadatas"]
        )

        deleted_count = len(existing_chunks["ids"])

        COLLECTION.delete(
            where={"document_id": document_id}
        )

        return deleted_count

    from sqlalchemy import text

    with engine.begin() as connection:

        result = connection.execute(
            text("""
                DELETE FROM knowledge_chunks
                WHERE document_id = :document_id
            """),
            {"document_id": document_id}
        )

        return result.rowcount


import chromadb
from pathlib import Path


# ==========================================
# 1. INITIALISE CHROMADB
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent
VECTOR_DB_PATH = BASE_DIR / "storage" / "vector_db"

client = chromadb.PersistentClient(
    path=str(VECTOR_DB_PATH)
)

collection = client.get_or_create_collection(
    name="knowflow_knowledge",
    metadata={"hnsw:space": "cosine"}
)


# ==========================================
# 2. STORE DOCUMENT CHUNKS
# ==========================================

def store_chunks(chunks, embeddings, metadata):

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Chunks and embeddings must have the same length."
        )

    if not chunks:
        return 0

    ids = []
    documents = []
    metadatas = []

    for chunk, chunk_embedding in zip(chunks, embeddings):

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

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(ids)


# ==========================================
# 3. SEARCH LATEST APPROVED VERSIONS
# ==========================================

def search_chunks(
    query_embedding,
    limit=5,
    archived_document_ids=None
):

    if archived_document_ids is None:
        archived_document_ids = []

    archived_document_ids = set(
        archived_document_ids
    )

    # Retrieve approved records
    approved_records = collection.get(
        where={"status": "approved"},
        include=["metadatas"]
    )

    if not approved_records["ids"]:
        return {
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }

    # Identify latest approved version per document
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
        return {
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }

    # Retrieve approved chunks
    results = collection.query(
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

    # Exclude archived documents and older versions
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

    # Sort by relevance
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


# ==========================================
# 4. DELETE PREVIOUS VERSIONS
# ==========================================

def delete_other_versions(document_id, keep_version_id):

    collection.delete(
        where={
            "$and": [
                {"document_id": document_id},
                {"version_id": {"$ne": keep_version_id}}
            ]
        }
    )


# ==========================================
# 5. INSPECT KNOWLEDGE BASE
# ==========================================

def check_collection():

    print(
        "Total indexed chunks:",
        collection.count()
    )

    results = collection.get(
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
# ==========================================
# 6. DELETE ALL CHUNKS FOR A DOCUMENT
# ==========================================

def delete_document_chunks(document_id):

    existing_chunks = collection.get(
        where={"document_id": document_id},
        include=["metadatas"]
    )

    deleted_count = len(existing_chunks["ids"])

    if deleted_count > 0:
        collection.delete(
            where={"document_id": document_id}
        )

    return deleted_count
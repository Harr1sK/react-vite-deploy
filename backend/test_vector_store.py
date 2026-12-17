
from app.services.vector_store import store_chunks, search_chunks
from app.services.embedding_service import embedding_service

chunks = [
    {
        "chunk_index": 0,
        "page_number": 1,
        "content": "Employees must change their passwords every 60 days."
    },
    {
        "chunk_index": 1,
        "page_number": 2,
        "content": "Employees can request annual leave through the HR portal."
    }
]

embeddings = embedding_service.generate_embeddings(
    [chunk["content"] for chunk in chunks]
)

metadata = {
    "document_id": 1,
    "version_id": 1,
    "version_number": 1,
    "title": "IT Employee Manual",
    "department": "IT"
}

stored = store_chunks(chunks, embeddings, metadata)

print("Stored chunks:", stored)

question = "How often must employees change passwords?"

query_embedding = embedding_service.generate_embedding(question)

results = search_chunks(query_embedding)

print("\nSEARCH RESULTS:")

for document in results["documents"][0]:
    print("-", document)

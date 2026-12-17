from app.services.vector_store import collection

# Remove test document ID 2 from the vector database
collection.delete(
    where={"document_id": 2}
)

print("Test document removed from the knowledge base.")

# Verify remaining records
results = collection.get(
    include=["metadatas"]
)

print("\nRemaining indexed documents:")

for metadata in results["metadatas"]:
    print(
        "Document ID:", metadata["document_id"],
        "| Version:", metadata["version_number"],
        "| Status:", metadata["status"]
    )

print("\nTotal remaining chunks:", len(results["ids"]))
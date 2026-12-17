from app.services.vector_store import collection

results = collection.get(
    where={"document_id": 2},
    include=["documents", "metadatas"]
)

for document, metadata in zip(
    results["documents"],
    results["metadatas"]
):
    print("\nPage:", metadata.get("page_number"))
    print("Content:", document)
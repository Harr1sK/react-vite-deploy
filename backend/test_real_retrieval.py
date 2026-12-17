
from app.services.embedding_service import embedding_service
from app.services.vector_store import search_chunks

question = "How often must employees change their passwords?"

# Convert the question into an embedding
query_embedding = embedding_service.generate_embedding(question)

# Search ChromaDB
results = search_chunks(query_embedding, limit=5)

print("\nQUESTION:", question)
print("\nRETRIEVED INFORMATION:\n")

for index, content in enumerate(results["documents"][0]):
    metadata = results["metadatas"][0][index]
    distance = results["distances"][0][index]

    print(f"Result {index + 1}")
    print("Document:", metadata["title"])
    print("Version:", metadata["version_number"])
    print("Page:", metadata["page_number"])
    print("Distance:", round(distance, 4))
    print("Content:", content)
    print("-" * 50)

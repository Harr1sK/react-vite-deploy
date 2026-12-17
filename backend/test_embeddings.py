from app.services.embedding_service import embedding_service

sentences = [
    "Employees must change their passwords every 60 days.",
    "Staff are required to update their passwords every two months.",
    "Employees can request annual leave through the HR portal."
]

embeddings = embedding_service.generate_embeddings(sentences)

print("Number of embeddings:", len(embeddings))

for index, embedding in enumerate(embeddings):

    print(f"\nSentence {index + 1}:")
    print(sentences[index])

    print("Vector dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])

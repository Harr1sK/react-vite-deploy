from app.services.rag_service import ask_knowledge_base

question = "How can employees request technical support, and which department should they contact?"

print("QUESTION:", question)
print("\nKNOWFLOW IS THINKING...\n")

result = ask_knowledge_base(question)

print("ANSWER:")
print(result["answer"])

print("\nSOURCES:")

for source in result["sources"]:
    print(
        f"- {source['document']} | "
        f"Version {source['version']} | "
        f"Page {source['page']}"
    )

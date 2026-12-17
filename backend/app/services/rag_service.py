import os
import json
import requests

from app.database import SessionLocal
from app.models import Document

from app.services.embedding_service import embedding_service
from app.services.vector_store import search_chunks


OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/chat"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3"
)

OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY")

OLLAMA_HEADERS = {
    "Content-Type": "application/json"
}

if OLLAMA_API_KEY:
    OLLAMA_HEADERS["Authorization"] = (
        f"Bearer {OLLAMA_API_KEY}"
    )


def ask_knowledge_base(question: str):

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    # ==========================================
    # 1. GENERATE QUESTION EMBEDDING
    # ==========================================

    query_embedding = embedding_service.generate_embedding(
        question
    )

    # ==========================================
    # 2. RETRIEVE ARCHIVED DOCUMENT IDS
    # ==========================================

    db = SessionLocal()

    try:
        archived_document_ids = [
            document_id
            for (document_id,) in db.query(Document.id).filter(
                Document.is_archived == True
            ).all()
        ]

    finally:
        db.close()

    # ==========================================
    # 3. RETRIEVE APPROVED KNOWLEDGE
    # ==========================================

    results = search_chunks(
        query_embedding,
        limit=5,
        archived_document_ids=archived_document_ids
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    # ==========================================
    # 4. FILTER BY RELEVANCE
    # ==========================================

    DISTANCE_THRESHOLD = 0.75

    filtered_results = [
        (document, metadata, distance)
        for document, metadata, distance in zip(
            documents,
            metadatas,
            distances
        )
        if distance <= DISTANCE_THRESHOLD
    ]

    if not filtered_results:
        return {
            "answer": (
                "I couldn't find relevant information "
                "in the approved company manuals."
            ),
            "sources": []
        }

    # ==========================================
    # 5. BUILD CONTEXT AND SOURCE REFERENCES
    # ==========================================

    context_parts = []
    source_lookup = {}

    for index, (content, metadata, distance) in enumerate(
        filtered_results,
        start=1
    ):

        source_id = f"S{index}"

        title = metadata.get("title", "Unknown document")
        version = metadata.get("version_number", "Unknown")
        page = metadata.get("page_number", "Unknown")

        source_lookup[source_id] = {
            "document": title,
            "version": version,
            "page": page
        }

        context_parts.append(
            f"""
Source ID: {source_id}
Document: {title}
Version: {version}
Page: {page}

Content:
{content}
"""
        )

    context = "\n\n".join(context_parts)

    # ==========================================
    # 6. PREPARE LLM INSTRUCTIONS
    # ==========================================

    system_prompt = """
You are KNOWFLOW, an AI assistant for company employees.

Answer questions using ONLY the provided company manual context.

Rules:
1. Never invent company policies or information.
2. If the context does not contain the answer, say that
   the information could not be found in the approved manuals.
3. Give clear and concise answers.
4. Use the highest version of a manual when answering
   questions about current policies.
5. Do not present information from older versions as current.
6. Only include information that directly answers the question.
7. Do not add unrelated recommendations or assumptions.
8. Identify the source IDs that directly support your answer.
9. Do not cite sources that were not used.
10. If no source supports the answer, return an empty source_ids list.

Return ONLY valid JSON in this exact structure:

{
    "answer": "Your answer with document, version and page citations.",
    "source_ids": ["S1"]
}
"""

    user_prompt = f"""
Company manual context:

{context}

Employee question:
{question}

Answer using only the provided context.

Return the answer and the IDs of the sources that directly
support it in the required JSON format.
"""

    # ==========================================
    # 7. SEND REQUEST TO OLLAMA
    # ==========================================

    try:

        response = requests.post(
            OLLAMA_URL,
            headers=OLLAMA_HEADERS,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
                "format": "json",
                "stream": False
            },
            timeout=120
        )

        response.raise_for_status()

        raw_answer = response.json()["message"]["content"]

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"Could not communicate with Ollama: {str(error)}"
        )

    # ==========================================
    # 8. PARSE LLM RESPONSE
    # ==========================================

    try:

        parsed_answer = json.loads(raw_answer)

        answer = parsed_answer.get(
            "answer",
            "I couldn't generate a reliable answer."
        )

        used_source_ids = parsed_answer.get(
            "source_ids",
            []
        )

        if not isinstance(used_source_ids, list):
            used_source_ids = []

    except (json.JSONDecodeError, AttributeError):

        answer = raw_answer
        used_source_ids = []

    # ==========================================
    # 9. RETURN RELEVANT SOURCES
    # ==========================================

    sources = []

    for source_id in used_source_ids:

        if source_id in source_lookup:

            source = source_lookup[source_id]

            if source not in sources:
                sources.append(source)

    return {
        "answer": answer,
        "sources": sources
    }

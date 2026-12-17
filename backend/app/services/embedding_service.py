
import os
import requests


class EmbeddingService:

    def __init__(self):
        self.backend = os.getenv(
            "EMBEDDING_BACKEND",
            "local"
        ).lower()

        self.model = None

        if self.backend == "local":
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer(
                "sentence-transformers/all-MiniLM-L6-v2"
            )

        elif self.backend == "supabase":
            self.function_url = os.getenv(
                "EMBEDDING_FUNCTION_URL",
                f"{os.getenv('SUPABASE_URL', '').rstrip('/')}/functions/v1/embed"
            )

            self.secret_key = os.getenv(
                "EMBEDDING_FUNCTION_SECRET_KEY"
            )

            if not self.function_url or not self.secret_key:
                raise RuntimeError(
                    "Supabase embedding URL and secret key must be configured."
                )

        else:
            raise ValueError(
                f"Unsupported embedding backend: {self.backend}"
            )

    def generate_embedding(self, text: str):
        """Generate an embedding for one text passage."""

        if not text or not text.strip():
            raise ValueError("Text cannot be empty.")

        return self.generate_embeddings([text])[0]

    def generate_embeddings(self, texts: list[str]):
        """Generate embeddings for multiple text passages."""

        if not texts:
            return []

        if any(
            not isinstance(text, str) or not text.strip()
            for text in texts
        ):
            raise ValueError("Texts cannot contain empty passages.")

        if self.backend == "local":
            embeddings = self.model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=True
            )

            return embeddings.tolist()

        return self._generate_supabase_embeddings(texts)

    def _generate_supabase_embeddings(self, texts: list[str]):
        """Generate embeddings using the Supabase Edge Function."""

        all_embeddings = []

        for start in range(0, len(texts), 16):
            batch = texts[start:start + 16]

            try:
                response = requests.post(
                    self.function_url,
                    headers={
                        "apikey": self.secret_key,
                        "Content-Type": "application/json"
                    },
                    json={"texts": batch},
                    timeout=120
                )

                response.raise_for_status()
                data = response.json()

            except requests.RequestException as error:
                raise RuntimeError(
                    f"Supabase embedding request failed: {error}"
                ) from error

            except ValueError as error:
                raise RuntimeError(
                    "Supabase returned an invalid JSON response."
                ) from error

            embeddings = data.get("embeddings")

            if (
                data.get("model") != "gte-small"
                or data.get("dimensions") != 384
                or not isinstance(embeddings, list)
                or len(embeddings) != len(batch)
            ):
                raise RuntimeError(
                    "Supabase returned an unexpected embedding response."
                )

            for embedding in embeddings:
                if (
                    not isinstance(embedding, list)
                    or len(embedding) != 384
                    or any(
                        not isinstance(value, (int, float))
                        for value in embedding
                    )
                ):
                    raise RuntimeError(
                        "Supabase returned an invalid embedding vector."
                    )

                all_embeddings.append(embedding)

        return all_embeddings


# Load the selected embedding backend once and reuse it.
embedding_service = EmbeddingService()

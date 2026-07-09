from openai import AsyncOpenAI

from oracle.config import get_settings


class BedrockEmbeddingService:
    """
    Service for generating embeddings using Bedrock via the OpenAI-compatible proxy.
    Since ALL things must be configured towards the single Bedrock API, we replace Voyage AI
    with Bedrock embeddings (e.g., Cohere Embed v3 or Titan Embeddings v2).
    """

    def __init__(self):
        self.settings = get_settings()
        self.client = AsyncOpenAI(
            api_key=self.settings.models.BEDROCK_API_KEY,
            base_url=self.settings.models.BEDROCK_PROXY_URL,
        )
        # Using Cohere English Embed v3 as default for Bedrock embeddings
        self.default_model = "cohere.embed-english-v3"
        self.dimension = (
            1024  # Cohere embed-english-v3 uses 1024 dims (matches our pgvector schema)
        )

    async def embed_text(self, text: str) -> list[float]:
        """Generate an embedding for a single text string."""
        response = await self.client.embeddings.create(model=self.default_model, input=text)
        return response.data[0].embedding

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a batch of text strings."""
        if not texts:
            return []

        response = await self.client.embeddings.create(model=self.default_model, input=texts)

        # Ensure results are sorted by their original index
        embeddings = [None] * len(texts)
        for data_obj in response.data:
            embeddings[data_obj.index] = data_obj.embedding

        return embeddings  # type: ignore


# Singleton
embedding_service = BedrockEmbeddingService()

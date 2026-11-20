from google import genai
from google.genai import types
from config import Config

class EmbeddingService:
    def __init__(self):
        if not Config.GEMINI_API_KEY:
            raise RuntimeError('GEMINI_API_KEY is missing. Add it to your .env file.')
        self.client=genai.Client(api_key=Config.GEMINI_API_KEY)
    def embed(self, text, task_type='RETRIEVAL_DOCUMENT'):
        # Gemini embedding model is configured independently from the chat model.
        result=self.client.models.embed_content(
            model=Config.GEMINI_EMBEDDING_MODEL,
            contents=text,
            config=types.EmbedContentConfig(task_type=task_type)
        )
        return list(result.embeddings[0].values)
    def embed_many(self, texts, task_type='RETRIEVAL_DOCUMENT'):
        return [self.embed(t, task_type) for t in texts]

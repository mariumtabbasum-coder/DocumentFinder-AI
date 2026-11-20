from services.embedding_service import EmbeddingService
from services.vector_service import VectorService
from config import Config
class SearchService:
    def __init__(self): self.embedder=EmbeddingService(); self.vectors=VectorService()
    def search(self, query, top_k=None, document_ids=None):
        if not query.strip(): raise ValueError('Enter a search query.')
        vector=self.embedder.embed(query,'RETRIEVAL_QUERY')
        return self.vectors.search(vector,top_k or Config.TOP_K,document_ids)

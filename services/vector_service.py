import chromadb
from config import Config

class VectorService:
    def __init__(self):
        self.client=chromadb.PersistentClient(path=Config.CHROMA_PATH)
        self.collection=self.client.get_or_create_collection(
            name='docfinder_chunks', metadata={'hnsw:space':'cosine'})
    def upsert(self, ids, embeddings, documents, metadatas):
        self.collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
    def search(self, embedding, top_k=5, document_ids=None):
        where={'document_id': {'$in': document_ids}} if document_ids else None
        result=self.collection.query(query_embeddings=[embedding], n_results=top_k, where=where,
                                     include=['documents','metadatas','distances'])
        rows=[]
        if result.get('ids'):
            for i, ident in enumerate(result['ids'][0]):
                distance=float(result['distances'][0][i])
                rows.append({'id':ident,'text':result['documents'][0][i],
                  'metadata':result['metadatas'][0][i],
                  'score':max(0.0,min(1.0,1.0-distance))})
        return rows
    def delete_document(self, document_id):
        self.collection.delete(where={'document_id':document_id})
    def count(self): return self.collection.count()

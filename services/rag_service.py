from services.search_service import SearchService
from ai.gemini_client import generate_text
from ai.prompts import DOCUMENT_SYSTEM
class RAGService:
    def answer(self, question, document_ids=None, top_k=5, history=None):
        history = history or []
        contextual_query = question
        if history:
            recent = history[-4:]
            context_lines = [f"{item.get('role','user')}: {item.get('content','')}" for item in recent]
            contextual_query = 'Recent conversation context:\n' + '\n'.join(context_lines) + '\nCurrent question: ' + question
        results=SearchService().search(contextual_query,top_k,document_ids)
        if not results: return {'answer':'I could not find relevant passages in your indexed documents. Try uploading or selecting another document.','sources':[]}
        context='\n\n'.join([f"[Source: {r['metadata'].get('filename')} | Page: {r['metadata'].get('page') or 'N/A'} | Chunk: {r['metadata'].get('chunk_index')}]\n{r['text']}" for r in results])
        history_text='\n'.join([f"{x.get('role','user')}: {x.get('content','')}" for x in history[-6:]])
        prompt=f"RECENT CONVERSATION (for follow-up context only):\n{history_text}\n\nDOCUMENT EXCERPTS:\n{context}\n\nUSER QUESTION: {question}\n\nAnswer with source citations."
        return {'answer':generate_text(prompt,DOCUMENT_SYSTEM),'sources':results}

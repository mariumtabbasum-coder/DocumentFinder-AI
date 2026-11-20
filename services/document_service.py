import uuid, os
from datetime import datetime, timezone
from pathlib import Path
from werkzeug.utils import secure_filename
from database.db import connect
from services.extraction_service import extract_text
from services.preprocessing_service import clean_text
from services.chunking_service import chunk_text
from services.embedding_service import EmbeddingService
from services.vector_service import VectorService
from config import Config

ALLOWED={'pdf','docx','txt'}
def now(): return datetime.now(timezone.utc).isoformat()
class DocumentService:
    def __init__(self): self.vectors=VectorService()
    def list_documents(self):
        with connect() as con:
            return [dict(r) for r in con.execute('SELECT * FROM documents ORDER BY created_at DESC')]
    def process_upload(self, file):
        original=secure_filename(file.filename or '')
        ext=Path(original).suffix.lower().lstrip('.')
        if ext not in ALLOWED: raise ValueError('Only PDF, DOCX and TXT files are supported.')
        if not original: raise ValueError('Please choose a file.')
        doc_id=str(uuid.uuid4())
        stored=f'{doc_id}.{ext}'
        path=Path(Config.UPLOAD_FOLDER)/stored
        file.save(path)
        size=path.stat().st_size
        if size == 0:
            path.unlink(missing_ok=True); raise ValueError('The selected file is empty.')
        with connect() as con:
            con.execute('INSERT INTO documents(id,filename,stored_name,file_type,file_size,status,created_at) VALUES(?,?,?,?,?,?,?)',
                (doc_id,original,stored,ext,size,'processing',now()))
        try:
            extracted=extract_text(path,ext)
            chunks=[]
            for page,text in extracted:
                cleaned=clean_text(text)
                chunks.extend(chunk_text(cleaned,page=page))
            if not chunks: raise ValueError('No readable text was found. Scanned PDFs may need OCR before they can be searched.')
            embedder=EmbeddingService()
            ids=[]; vectors=[]; texts=[]; metadata=[]
            for i,ch in enumerate(chunks):
                ids.append(f'{doc_id}_{i}')
                vectors.append(embedder.embed(ch['text'],'RETRIEVAL_DOCUMENT'))
                texts.append(ch['text'])
                metadata.append({'document_id':doc_id,'filename':original,'chunk_index':i,
                                 'page':ch['page'] or 0,'start':ch['start'],'end':ch['end']})
            self.vectors.upsert(ids,vectors,texts,metadata)
            with connect() as con:
                con.execute('UPDATE documents SET status=?,chunk_count=? WHERE id=?',('ready',len(chunks),doc_id))
                con.execute('INSERT INTO activity(event,detail,created_at) VALUES(?,?,?)',('Document indexed',original,now()))
            return {'id':doc_id,'filename':original,'file_type':ext,'file_size':size,'status':'ready','chunk_count':len(chunks)}
        except Exception as exc:
            with connect() as con: con.execute('UPDATE documents SET status=?,error=? WHERE id=?',('error',str(exc),doc_id))
            raise
    def delete(self, doc_id):
        with connect() as con:
            row=con.execute('SELECT stored_name,filename FROM documents WHERE id=?',(doc_id,)).fetchone()
            if not row: return False
            self.vectors.delete_document(doc_id)
            (Path(Config.UPLOAD_FOLDER)/row['stored_name']).unlink(missing_ok=True)
            con.execute('DELETE FROM documents WHERE id=?',(doc_id,))
            con.execute('INSERT INTO activity(event,detail,created_at) VALUES(?,?,?)',('Document deleted',row['filename'],now()))
        return True
    def get(self, doc_id):
        with connect() as con:
            row=con.execute('SELECT * FROM documents WHERE id=?',(doc_id,)).fetchone()
            return dict(row) if row else None

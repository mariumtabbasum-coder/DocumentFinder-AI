import uuid, json
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from database.db import connect
from services.document_service import DocumentService
from services.extraction_service import extract_text
from config import Config
from pathlib import Path
from services.search_service import SearchService
from services.rag_service import RAGService
from services.action_service import assistant_reply

api=Blueprint('api',__name__)
def now(): return datetime.now(timezone.utc).isoformat()
def fail(exc,code=400): return jsonify({'error':str(exc)}),code

@api.get('/dashboard')
def dashboard():
    with connect() as con:
        docs=con.execute('SELECT COUNT(*) n FROM documents').fetchone()['n']
        chunks=con.execute('SELECT COALESCE(SUM(chunk_count),0) n FROM documents').fetchone()['n']
        chats=con.execute('SELECT COUNT(*) n FROM conversations').fetchone()['n']
        activity=[dict(r) for r in con.execute('SELECT * FROM activity ORDER BY id DESC LIMIT 6')]
        searches=con.execute("SELECT COUNT(*) n FROM activity WHERE event='Semantic search'").fetchone()['n']
    return jsonify({'documents':docs,'chunks':chunks,'conversations':chats,'searches':searches,'activity':activity})

@api.get('/documents')
def documents(): return jsonify({'documents':DocumentService().list_documents()})

@api.post('/documents/upload')
def upload():
    if 'files' not in request.files: return fail('Choose at least one file.')
    results=[]; errors=[]
    service=DocumentService()
    for file in request.files.getlist('files'):
        if not file.filename: continue
        try: results.append(service.process_upload(file))
        except Exception as exc: errors.append({'filename':file.filename,'error':str(exc)})
    if not results and errors: return jsonify({'error':'No files were indexed.','details':errors}),400
    return jsonify({'uploaded':results,'errors':errors}),201

@api.get('/documents/<doc_id>/preview')
def preview_document(doc_id):
    doc=DocumentService().get(doc_id)
    if not doc: return fail('Document not found.',404)
    try:
        pages=extract_text(Path(Config.UPLOAD_FOLDER)/doc['stored_name'],doc['file_type'])
        return jsonify({'filename':doc['filename'],'pages':[{'page':p,'text':t} for p,t in pages]})
    except Exception as exc: return fail(exc,500)

@api.delete('/documents/<doc_id>')
def delete_document(doc_id):
    if not DocumentService().delete(doc_id): return fail('Document not found.',404)
    return jsonify({'success':True})

@api.post('/search')
def search():
    data=request.get_json(silent=True) or {}
    try:
        results=SearchService().search(data.get('query',''),int(data.get('top_k',5)),data.get('document_ids') or None)
        with connect() as con: con.execute('INSERT INTO activity(event,detail,created_at) VALUES(?,?,?)',('Semantic search',data.get('query','')[:160],now()))
        return jsonify({'results':results,'count':len(results)})
    except Exception as exc: return fail(exc,500 if 'API' in str(exc) else 400)

@api.post('/chat')
def chat():
    data=request.get_json(silent=True) or {}; message=(data.get('message') or '').strip()
    if not message: return fail('Write a message first.')
    conversation_id=data.get('conversation_id') or str(uuid.uuid4())
    with connect() as con:
        exists=con.execute('SELECT id FROM conversations WHERE id=?',(conversation_id,)).fetchone()
        if not exists:
            con.execute('INSERT INTO conversations(id,title,mode,created_at,updated_at) VALUES(?,?,?,?,?)',
                        (conversation_id,message[:48],'document',now(),now()))
        history=[dict(r) for r in con.execute('SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id',(conversation_id,))]
    try:
        result=RAGService().answer(message,data.get('document_ids') or None,history=history)
        with connect() as con:
            con.execute('INSERT INTO messages(conversation_id,role,content,sources,created_at) VALUES(?,?,?,?,?)',(conversation_id,'user',message,'[]',now()))
            con.execute('INSERT INTO messages(conversation_id,role,content,sources,created_at) VALUES(?,?,?,?,?)',(conversation_id,'assistant',result['answer'],json.dumps(result['sources']),now()))
            con.execute('UPDATE conversations SET updated_at=? WHERE id=?',(now(),conversation_id))
        return jsonify({'conversation_id':conversation_id,**result})
    except Exception as exc: return fail(exc,500)

@api.post('/assistant')
def assistant():
    data=request.get_json(silent=True) or {}; message=(data.get('message') or '').strip()
    if not message: return fail('Write a message first.')
    try:
        result=assistant_reply(message,data.get('history') or [])
        return jsonify(result)
    except Exception as exc: return fail(exc,500)

@api.get('/history')
def history():
    with connect() as con:
        rows=[dict(r) for r in con.execute('SELECT * FROM conversations ORDER BY updated_at DESC LIMIT 50')]
    return jsonify({'conversations':rows})

@api.get('/history/<conversation_id>')
def conversation(conversation_id):
    with connect() as con:
        rows=[dict(r) for r in con.execute('SELECT * FROM messages WHERE conversation_id=? ORDER BY id',(conversation_id,))]
    return jsonify({'messages':rows})

@api.delete('/history/<conversation_id>')
def delete_conversation(conversation_id):
    with connect() as con:
        result=con.execute('DELETE FROM conversations WHERE id=?',(conversation_id,))
        if not result.rowcount: return fail('Conversation not found.',404)
    return jsonify({'success':True})

@api.get('/insights')
def insights():
    docs=DocumentService().list_documents()
    return jsonify({'documents':docs,'total_chunks':sum(d['chunk_count'] for d in docs),
                    'file_types':{t:sum(1 for d in docs if d['file_type']==t) for t in ['pdf','docx','txt']}})

import json, re
from datetime import date
import requests
from ai.gemini_client import get_client
from ai.prompts import GENERAL_SYSTEM
from google.genai import types
from services.search_service import SearchService
from services.rag_service import RAGService
from services.document_service import DocumentService
from config import Config

FUNCTIONS=[
 {'name':'search_documents','description':'Search the uploaded document library for relevant passages.','parameters':{'type':'OBJECT','properties':{'query':{'type':'STRING','description':'Natural language search query'}},'required':['query']}},
 {'name':'summarize_document','description':'Summarize one uploaded document by its exact filename.','parameters':{'type':'OBJECT','properties':{'filename':{'type':'STRING'}},'required':['filename']}},
 {'name':'extract_key_points','description':'Extract the most important points from an uploaded document.','parameters':{'type':'OBJECT','properties':{'filename':{'type':'STRING'}},'required':['filename']}},
 {'name':'find_topics','description':'Identify the main topics covered by an uploaded document.','parameters':{'type':'OBJECT','properties':{'filename':{'type':'STRING'}},'required':['filename']}},
 {'name':'calculate_statistics','description':'Return basic statistics about the indexed document library.','parameters':{'type':'OBJECT','properties':{},'required':[]}},
 {'name':'compare_documents','description':'Compare two uploaded documents by filename.','parameters':{'type':'OBJECT','properties':{'filename_a':{'type':'STRING'},'filename_b':{'type':'STRING'}},'required':['filename_a','filename_b']}},
 {'name':'calculate','description':'Perform a basic arithmetic calculation.','parameters':{'type':'OBJECT','properties':{'expression':{'type':'STRING'}},'required':['expression']}},
 {'name':'calculate_age','description':'Calculate a person age from a date of birth in YYYY-MM-DD format.','parameters':{'type':'OBJECT','properties':{'date_of_birth':{'type':'STRING'},'as_of_date':{'type':'STRING','description':'Optional YYYY-MM-DD date; defaults to today'}},'required':['date_of_birth']}},
 {'name':'convert_currency','description':'Convert an amount between currencies using a current public exchange-rate service.','parameters':{'type':'OBJECT','properties':{'amount':{'type':'NUMBER'},'from_currency':{'type':'STRING'},'to_currency':{'type':'STRING'}},'required':['amount','from_currency','to_currency']}},
 {'name':'get_weather','description':'Get current weather conditions for a city using a public weather service.','parameters':{'type':'OBJECT','properties':{'location':{'type':'STRING'}},'required':['location']}}
]

def safe_calculate(expression):
    if not re.fullmatch(r'[0-9+\-*/(). %]+',expression): raise ValueError('Only basic arithmetic is supported.')
    return eval(expression,{'__builtins__':{}},{})

def run_tool(name,args):
    if name=='calculate': return {'result':safe_calculate(args['expression'])}
    if name=='calculate_age':
        born=date.fromisoformat(args['date_of_birth']); today=date.fromisoformat(args['as_of_date']) if args.get('as_of_date') else date.today()
        if born>today: raise ValueError('Date of birth cannot be in the future.')
        age=today.year-born.year-((today.month,today.day)<(born.month,born.day))
        return {'age':age,'as_of':today.isoformat()}
    if name=='convert_currency':
        amount=float(args['amount']); base=args['from_currency'].upper(); target=args['to_currency'].upper()
        response=requests.get(f'https://api.frankfurter.app/latest?amount={amount}&from={base}&to={target}',timeout=12); response.raise_for_status()
        payload=response.json(); return {'amount':amount,'from':base,'to':target,'result':payload.get('rates',{}).get(target),'date':payload.get('date')}
    if name=='get_weather':
        location=args['location']; geo=requests.get('https://geocoding-api.open-meteo.com/v1/search',params={'name':location,'count':1,'language':'en','format':'json'},timeout=12); geo.raise_for_status()
        places=geo.json().get('results') or []
        if not places: return {'error':f'Could not find location: {location}'}
        place=places[0]; weather=requests.get('https://api.open-meteo.com/v1/forecast',params={'latitude':place['latitude'],'longitude':place['longitude'],'current':'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m'},timeout=12); weather.raise_for_status()
        return {'location':f"{place['name']}, {place.get('country','')}",'current':weather.json().get('current',{})}
    if name=='search_documents': return {'results':SearchService().search(args['query'],5)}
    docs=DocumentService().list_documents()
    if name=='calculate_statistics':
        return {'document_count':len(docs),'chunk_count':sum(d.get('chunk_count',0) for d in docs),'total_bytes':sum(d.get('file_size',0) for d in docs),'file_types':{t:sum(1 for d in docs if d.get('file_type')==t) for t in ['pdf','docx','txt']}}
    if name in ('summarize_document','extract_key_points','find_topics'):
        doc=next((d for d in docs if d['filename'].lower()==args['filename'].lower()),None)
        if not doc: return {'error':'Document not found.'}
        prompts={'summarize_document':'Provide a structured summary of this document, including its purpose and main conclusions.',
                 'extract_key_points':'Extract the most important key points from this document as a clear numbered list.',
                 'find_topics':'Identify the main topics and subtopics covered by this document.'}
        return RAGService().answer(prompts[name],[doc['id']],8)
    if name=='compare_documents':
        a=next((d for d in docs if d['filename'].lower()==args['filename_a'].lower()),None)
        b=next((d for d in docs if d['filename'].lower()==args['filename_b'].lower()),None)
        if not a or not b: return {'error':'One or both documents were not found.'}
        ra=RAGService().answer('Summarize the main topics, claims and key facts.',[a['id']],6)
        rb=RAGService().answer('Summarize the main topics, claims and key facts.',[b['id']],6)
        return {'document_a':ra,'document_b':rb}
    return {'error':'Unknown tool'}

def assistant_reply(message, history=None):
    client=get_client()
    docs=[d for d in DocumentService().list_documents() if d.get('status')=='ready' and d.get('chunk_count',0)>0]
    # Route explicit summarize requests directly through document retrieval. This avoids
    # Gemini guessing an unrelated tool when the user says "my uploaded document".
    wants_summary=bool(re.search(r'\b(summar(?:y|ize|ise)|key points|main topics)\b',message,re.I))
    if wants_summary and not docs:
        return {'answer':'I could not find an indexed document to summarize. Upload a readable PDF, DOCX or TXT file first.','actions':[]}
    if wants_summary and docs:
        result=RAGService().answer(message,[d['id'] for d in docs],top_k=10)
        return {'answer':result['answer'],'actions':[{'tool':'summarize_document','result':result}]}
    tool=types.Tool(function_declarations=[types.FunctionDeclaration(**f) for f in FUNCTIONS])
    contents=[]
    for item in (history or [])[-8:]:
        role='model' if item.get('role')=='assistant' else 'user'
        contents.append(types.Content(role=role,parts=[types.Part(text=item.get('content',''))]))
    contents.append(types.Content(role='user',parts=[types.Part(text=message)]))
    inventory=', '.join(d['filename'] for d in docs) or 'No indexed documents are currently ready.'
    system_instruction=f"{GENERAL_SYSTEM}\nIndexed documents: {inventory}. For document summaries, use the exact indexed filename and summarize_document tool. For questions about document contents, search_documents first."
    response=client.models.generate_content(model=Config.GEMINI_CHAT_MODEL,contents=contents,
        config=types.GenerateContentConfig(system_instruction=system_instruction,tools=[tool],temperature=0.35))
    calls=getattr(response,'function_calls',None)
    if calls:
        parts=[]; summaries=[]
        for call in calls:
            result=run_tool(call.name,dict(call.args or {}))
            summaries.append({'tool':call.name,'result':result})
            parts.append(types.Part.from_function_response(name=call.name,response={'result':result}))
        contents.append(response.candidates[0].content)
        contents.append(types.Content(role='user',parts=parts))
        final=client.models.generate_content(model=Config.GEMINI_CHAT_MODEL,contents=contents,
            config=types.GenerateContentConfig(system_instruction=GENERAL_SYSTEM,temperature=0.35))
        answer=final.text
        if not answer:
            readable=[]
            for item in summaries:
                result=item['result']
                if result.get('answer'):
                    readable.append(result['answer'])
                elif result.get('results'):
                    readable.extend(f"{row.get('metadata',{}).get('filename','Document')}: {row.get('text','')}" for row in result['results'])
                elif item['tool']=='calculate_statistics':
                    readable.append(f"Your library has {result.get('document_count',0)} documents and {result.get('chunk_count',0)} searchable passages.")
                elif 'result' in result:
                    readable.append(f"{result.get('expression','Result')}: {result['result']}")
                else:
                    readable.append(json.dumps(result,ensure_ascii=False))
            answer='\n\n'.join(readable) or 'The action finished but did not return a result.'
        return {'answer':answer,'actions':summaries}
    return {'answer':response.text or 'I could not generate a response.','actions':[]}

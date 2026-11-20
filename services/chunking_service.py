from config import Config

def chunk_text(text, page=None, size=None, overlap=None):
    size=size or Config.CHUNK_SIZE
    overlap=overlap if overlap is not None else Config.CHUNK_OVERLAP
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError('Chunk overlap must be smaller than chunk size.')
    text=text.strip()
    chunks=[]
    start=0
    while start < len(text):
        end=min(start+size,len(text))
        if end < len(text):
            boundary=max(text.rfind(' ',start,end),text.rfind('\n',start,end))
            if boundary > start + int(size*.65): end=boundary
        piece=text[start:end].strip()
        if piece:
            chunks.append({'text':piece,'page':page,'start':start,'end':end})
        if end >= len(text): break
        start=max(end-overlap,start+1)
    return chunks

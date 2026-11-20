from services.chunking_service import chunk_text

def test_chunks_cover_text():
    text='word '*1000
    chunks=chunk_text(text,size=300,overlap=40)
    assert len(chunks)>1
    assert all(c['text'] for c in chunks)

def test_invalid_overlap():
    try: chunk_text('abc',size=10,overlap=10)
    except ValueError: return
    assert False, 'Expected invalid overlap to raise ValueError'

from pathlib import Path
from pypdf import PdfReader
from docx import Document

def extract_text(path, file_type):
    path=Path(path)
    if file_type == 'pdf':
        reader=PdfReader(str(path))
        pages=[]
        for i,page in enumerate(reader.pages, start=1):
            pages.append((i, page.extract_text() or ''))
        return pages
    if file_type == 'docx':
        doc=Document(str(path))
        text='\n'.join(p.text for p in doc.paragraphs if p.text.strip())
        return [(None,text)]
    if file_type == 'txt':
        return [(None,path.read_text(encoding='utf-8', errors='replace'))]
    raise ValueError('Unsupported file type')

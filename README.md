# DocFinder AI

**Intelligent Document Search & RAG Assistant** — upload documents, search by meaning, chat with sources, and use AI actions in one responsive workspace.

## Features

- PDF, DOCX and TXT upload with validation and text extraction.
- Text preprocessing, configurable chunking and overlap.
- Gemini embeddings (`google-genai`) and persistent ChromaDB cosine vector search.
- Top-K semantic retrieval with source metadata and similarity scores.
- RAG document chat with source references and saved conversation history.
- Gemini function calling for document search, document summarization, key-point/topic extraction, document comparison, library statistics, arithmetic, age calculation, current weather lookup and currency conversion.
- SQLite metadata, responsive Burgundy Archive UI, dashboard, insights and activity feed.
- Desktop sidebar; mobile right-side hamburger opens the full navigation. Layout prevents page-level horizontal overflow.

## Requirements

- Python 3.10+
- A Gemini API key with access to the configured chat and embedding models.
- Windows, macOS or Linux.

## Setup (Windows PowerShell)

```powershell
cd DocFinder-AI
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and set `GEMINI_API_KEY`. Keep the key private; never commit `.env` to GitHub.

```powershell
python app.py
```

Open **http://127.0.0.1:5000**.

## Setup (macOS / Linux)

```bash
cd DocFinder-AI
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add GEMINI_API_KEY
python app.py
```

## Models and embedding dimensions

The chat model and embedding model are configured separately in `.env`:

- `GEMINI_CHAT_MODEL` defaults to `gemini-3.5-flash-lite`.
- `GEMINI_EMBEDDING_MODEL` defaults to `gemini-embedding-2`.

The embedding integration requests the Gemini retrieval-document / retrieval-query task types. The actual returned vector length is controlled by the model/API; ChromaDB stores the returned vectors and requires consistent dimensions within the collection. If your selected embedding model or account does not support `gemini-embedding-2` or the configured task types, set `GEMINI_EMBEDDING_MODEL` to an embedding model available to your API key and check its current Google GenAI SDK documentation. If you change embedding model or vector dimensionality after indexing files, delete the local `vector_store/` contents and re-upload/re-index all documents so vectors are consistent.

`EMBEDDING_DIMENSIONS` is retained as a configuration note for model compatibility; the current implementation stores the full vector returned by the SDK rather than truncating it.

## How it works

1. Upload a PDF, DOCX or TXT file.
2. The extraction layer reads text (image-only/scanned PDFs need OCR and are not extracted by this version).
3. Preprocessing normalizes whitespace and chunking creates overlapping passages.
4. Gemini creates retrieval-document embeddings; ChromaDB stores vectors and metadata.
5. A search query is embedded as a retrieval query and matched using cosine distance.
6. RAG sends retrieved passages to Gemini and asks it to answer with filename/page/chunk citations.
7. The AI Assistant can invoke declared tools for document search, summaries, key points, topics, comparisons, library statistics, arithmetic, age calculation, weather lookup and currency conversion.

## Test

```bash
pytest
```

## Vercel deployment

The Flask app is configured as a Vercel function. Import this project directory as the Vercel project root and add `GEMINI_API_KEY` in the Vercel project environment variables before deploying. Vercel serves the files in `public/` as static assets. The upload UI enforces a 4 MB total request limit on Vercel because Vercel Functions reject request bodies above 4.5 MB; local uploads allow 20 MB total per request.

Vercel function storage under `/tmp` is temporary and isolated between function instances. This deployment configuration lets the app start and keeps its API routes same-origin, but uploaded files, SQLite records and ChromaDB vectors are not durable across cold starts or instances. For a persistent multi-request deployment, configure external object storage, a managed database and a hosted vector database before relying on uploaded documents in production. Set the Gemini key in Vercel's environment settings; the local `.env` file is not deployed.

## Data and privacy

Uploaded files, SQLite metadata and ChromaDB vectors are stored locally in `uploads/`, `instance/` and `vector_store/`. Text is sent to Google's Gemini API for embedding and AI generation. Do not upload confidential documents unless you are comfortable with the API provider's data handling terms. Back up these folders if you need to preserve your local workspace.

## Current scope / limitations

- PDF text extraction works for text-based PDFs; scanned image PDFs require OCR (not included).
- DOCX paragraph text is extracted; embedded images, complex tables and tracked changes are not fully parsed.
- Search analytics counter is a placeholder in the dashboard; activity records are logged.
- Document comparison is performed by separately summarizing both selected files and asking the assistant to compare the results.
- Weather and currency tools use public third-party endpoints and require an internet connection.
- The development server is for local development. Production deployment needs HTTPS, authentication, rate limiting, persistent disk, background indexing for large batches, and stricter upload isolation.
- This starter uses a local single-workspace model, not multi-user authentication.

## Project structure

```text
DocFinder-AI/
├── app.py, config.py
├── ai/                  # Gemini client and prompts
├── database/            # SQLite schema and connection
├── routes/              # Flask API endpoints
├── services/            # extraction, chunking, embeddings, search, RAG
├── tools/               # reserved for additional custom tools
├── templates/           # responsive workspace UI
├── public/static/css/   # Burgundy Archive theme (Vercel CDN assets)
├── public/static/js/    # frontend interactions and API calls
├── uploads/             # local uploaded files (gitignored)
├── vector_store/        # persistent ChromaDB data (gitignored)
├── instance/            # SQLite database (gitignored)
└── tests/
```

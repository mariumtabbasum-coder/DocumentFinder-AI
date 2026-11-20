import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
# Load the project's .env for direct `python app.py` runs as well as Flask CLI.
load_dotenv(BASE_DIR / '.env')

# Vercel functions have a read-only deployment bundle and only ephemeral /tmp.
RUNTIME_DIR = Path('/tmp/docfinder-ai') if os.getenv('VERCEL') else BASE_DIR

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'change-this-development-secret')
    # Function gateways reject larger request bodies before Flask can handle them.
    MAX_CONTENT_LENGTH = (4 * 1024 * 1024 - 64 * 1024) if os.getenv('VERCEL') else 20 * 1024 * 1024
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', str(RUNTIME_DIR / 'uploads'))
    CHROMA_PATH = os.getenv('CHROMA_PATH', str(RUNTIME_DIR / 'vector_store'))
    DATABASE_PATH = os.getenv('DATABASE_PATH', str(RUNTIME_DIR / 'instance' / 'docfinder.db'))
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    GEMINI_CHAT_MODEL = os.getenv('GEMINI_CHAT_MODEL', 'gemini-3.5-flash-lite')
    GEMINI_EMBEDDING_MODEL = os.getenv('GEMINI_EMBEDDING_MODEL', 'gemini-embedding-2')
    EMBEDDING_DIMENSIONS = int(os.getenv('EMBEDDING_DIMENSIONS', '768'))
    CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', '1000'))
    CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP', '150'))
    TOP_K = int(os.getenv('TOP_K', '5'))

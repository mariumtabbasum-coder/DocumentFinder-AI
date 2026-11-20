from google import genai
from google.genai import types
from config import Config

def get_client():
    if not Config.GEMINI_API_KEY: raise RuntimeError('GEMINI_API_KEY is missing. Add it to .env.')
    return genai.Client(api_key=Config.GEMINI_API_KEY)

def generate_text(prompt, system_instruction=None):
    client=get_client()
    config=types.GenerateContentConfig(system_instruction=system_instruction, temperature=0.3)
    response=client.models.generate_content(model=Config.GEMINI_CHAT_MODEL, contents=prompt, config=config)
    return response.text or 'I could not generate a response.'

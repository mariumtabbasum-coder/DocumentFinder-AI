import os
from flask import Flask, render_template, request, jsonify
from pathlib import Path
from config import Config
from database.db import init_db
from routes.api import api

app = Flask(__name__, static_folder='public/static', static_url_path='/static')
app.config.from_object(Config)
Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)
Path(app.config['CHROMA_PATH']).mkdir(parents=True, exist_ok=True)
Path(app.config['DATABASE_PATH']).parent.mkdir(parents=True, exist_ok=True)
init_db()
app.register_blueprint(api, url_prefix='/api')

@app.get('/')
def index():
    return render_template('index.html', app_name='DocFinder AI', is_vercel=bool(os.getenv('VERCEL')))

@app.get('/health')
def health():
    return jsonify({'status':'ok','app':'DocFinder AI'})

@app.errorhandler(413)
def too_large(_):
    limit = '4 MB total on Vercel' if os.getenv('VERCEL') else '20 MB per request'
    return jsonify({'error':f'Upload is too large. Maximum size is {limit}.'}), 413

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=False)

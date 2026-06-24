import http.server
import socketserver
import urllib.request
import urllib.parse
from urllib.error import URLError, HTTPError
import http.server
import socketserver
import json
import os
import sys
import time
import subprocess
import sqlite3
import secrets
import hashlib
import re
import hmac
from urllib.parse import parse_qs, urlparse

# Load config.env if it exists
if os.path.exists('config.env'):
    with open('config.env', 'r') as f:
        for line in f:
            if '=' in line:
                key, value = line.strip().split('=', 1)
                os.environ[key] = value

PORT = 8000
DB_FILE = 'comic.db'

# ---------------------------------------------------------
# Database Initialization
# ---------------------------------------------------------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    
    # Simple Local Schema
    cur.execute('''CREATE TABLE IF NOT EXISTS comics 
                   (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    title TEXT, 
                    panels TEXT, 
                    created_at REAL)''')
    
    # Legacy User table remains for compatibility but isn't used for auth
    cur.execute('''CREATE TABLE IF NOT EXISTS users 
                   (email TEXT PRIMARY KEY, 
                    password_hash TEXT, 
                    salt TEXT, 
                    role TEXT, 
                    credits INTEGER DEFAULT 5,
                    created_at REAL)''')
    
    conn.commit()
    conn.close()

init_db()

# ---------------------------------------------------------
# Server
# ---------------------------------------------------------

class MyRequestHandler(http.server.SimpleHTTPRequestHandler):
    
    def send_json(self, status, data):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        try:
            body = self.rfile.read(content_length)
            data = json.loads(body)
        except:
            data = {}
        
        if self.path == '/save': self.handle_save(data)
        elif self.path == '/api/user/deduct': self.handle_deduct(data)
        elif self.path == '/api/payment/create-order': self.handle_create_order(data)
        elif self.path == '/api/payment/verify': self.handle_verify_payment(data)
        elif self.path == '/api/comics/save': self.handle_save_comic(data)
        elif self.path == '/api/pipeline/start': self.handle_start_pipeline(data)
        elif self.path == '/api/generate_local': self.handle_generate_local(data)
        else: self.send_error(404)

    def handle_start_pipeline(self, data):
        topic = data.get('topic')
        if not topic:
            self.send_json(400, {'error': 'Missing topic'})
            return

        faceless = data.get('faceless', False)
        openai_key = data.get('openai_key', '')

        # Use quick_reel.py — works with DALL-E 3 or Pollinations (no local models needed)
        pipeline_script = os.path.join(os.getcwd(), 'quick_reel.py')
        if not os.path.exists(pipeline_script):
            pipeline_script = os.path.join(os.getcwd(), 'main_pipeline.py')

        # Prefer system python3; fall back to venv if it exists
        venv_python = os.path.expanduser("~/comic/venv/bin/python3")
        python_exec = venv_python if os.path.exists(venv_python) else sys.executable

        try:
            args = [python_exec, pipeline_script, topic]
            if faceless:
                args.append("--faceless")
            if openai_key:
                args += ["--openai-key", openai_key]

            # Run in Comicon directory so output/ is relative to it
            subprocess.Popen(args, cwd=os.getcwd())
            self.send_json(200, {
                'status': 'success',
                'message': 'Pipeline started! Video will be ready at /output/reel.mp4 in ~2 minutes.',
                'topic': topic
            })
        except Exception as e:
            self.send_json(500, {'error': str(e)})

    def handle_generate_local(self, data):
        prompt = data.get('prompt')
        model = data.get('model')
        steps = data.get('steps', 30)
        cfg = data.get('cfgScale', 7.0)
        neg_prompt = data.get('negativePrompt', "")
        
        venv_python = os.path.expanduser("~/comic/venv/bin/python3")
        inference_script = os.path.join(os.getcwd(), 'inference.py')
        
        try:
            args = [venv_python, inference_script, prompt, model, "None", str(steps), str(cfg), neg_prompt]
            result = subprocess.run(args, capture_output=True, text=True)
            
            if result.returncode == 0:
                output = json.loads(result.stdout)
                self.send_json(200, output)
            else:
                self.send_json(500, {'error': result.stderr or 'Inference failed'})
        except Exception as e:
            self.send_json(500, {'error': str(e)})

    def do_GET(self):
        # Serve output/reel.mp4 and other generated files
        if self.path.startswith('/output/'):
            file_path = self.path.lstrip('/')
            if os.path.exists(file_path):
                ext = os.path.splitext(file_path)[1].lower()
                mime = {'mp4': 'video/mp4', 'png': 'image/png', 'jpg': 'image/jpeg', 'txt': 'text/plain'}.get(ext.lstrip('.'), 'application/octet-stream')
                self.send_response(200)
                self.send_header('Content-Type', mime)
                self.send_header('Content-Length', str(os.path.getsize(file_path)))
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                with open(file_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_error(404)
        elif self.path.startswith('/panels/'):
            file_path = self.path.lstrip('/')
            if os.path.exists(file_path):
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                with open(file_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_error(404)
        elif self.path.startswith('/api/user/me'):
            self.send_json(200, {'email': 'local-admin@comicforge.io', 'credits': 'Unlimited', 'role': 'admin'})
        elif self.path.startswith('/api/comics/list'):
            self.handle_list_comics()
        elif self.path.startswith('/api/comics/get'):
            self.handle_get_comic()
        elif self.path.startswith('/proxy?'):
            self.handle_proxy_get()
        else:
            super().do_GET()

    def handle_save(self, data):
        # Implementation remains similar but simplified
        title = data.get('title', 'Untitled')
        panels = json.dumps(data.get('panels', []))
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("INSERT INTO comics (title, panels, created_at) VALUES (?, ?, ?)", (title, panels, time.time()))
        conn.commit()
        conn.close()
        self.send_json(200, {'status': 'success'})

    def handle_deduct(self, data):
        self.send_json(200, {'status': 'success', 'remaining': 'Unlimited'})

    def handle_create_order(self, data):
        pass

    def handle_verify_payment(self, data):
        self.send_json(200, {'status': 'success', 'message': 'Payment Verified (Simulation)'})

    def handle_proxy_get(self):
        query = parse_qs(urlparse(self.path).query)
        target_url = query.get('url', [None])[0]
        if not target_url:
            self.send_error(400, "Missing URL")
            return
        
        # Security: Only allow internal paths or whitelisted domains
        # For local mode, we allow all for now.
        try:
            import requests
            if target_url.startswith('http'):
                resp = requests.get(target_url, stream=True)
                self.send_response(resp.status_code)
                for k, v in resp.headers.items():
                    if k.lower() not in ['content-encoding', 'transfer-encoding', 'content-length']:
                        self.send_header(k, v)
                self.end_headers()
                for chunk in resp.iter_content(chunk_size=8192):
                    self.wfile.write(chunk)
            else:
                # Local file access for saved images
                if os.path.exists(target_url):
                    self.send_response(200)
                    self.send_header('Content-Type', 'image/png')
                    self.end_headers()
                    with open(target_url, 'rb') as f:
                        self.wfile.write(f.read())
                else:
                    self.send_error(404)
        except Exception as e:
            self.send_error(500, str(e))

    def handle_save_comic(self, data):
        title = data.get('title')
        panels = json.dumps(data.get('panels'))
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("INSERT INTO comics (title, panels, created_at) VALUES (?, ?, ?)", (title, panels, time.time()))
        conn.commit()
        conn.close()
        self.send_json(201, {'status': 'success'})

    def handle_list_comics(self):
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT id, title, created_at FROM comics ORDER BY created_at DESC")
        rows = cur.fetchall()
        data = [dict(r) for r in rows]
        conn.close()
        self.send_json(200, {'data': data})

    def handle_get_comic(self):
        query = parse_qs(urlparse(self.path).query)
        cid = query.get('id', [None])[0]
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT * FROM comics WHERE id = ?", (cid,))
        row = cur.fetchone()
        conn.close()
        if row:
            res = dict(row)
            res['data'] = json.loads(res['panels'])
            self.send_json(200, res)
        else:
            self.send_json(404, {'error': 'Not found'})

if __name__ == "__main__":
    # Optimized Server Class with Port Reuse
    class ReuseAddrTCPServer(socketserver.TCPServer):
        allow_reuse_address = True

    # Server Configuration
    PORT = 8000

    print(f"--- Comicon Local Kernel v1.0 starting ---")
    print(f"--- Access via http://localhost:{PORT} ---")

    try:
        with ReuseAddrTCPServer(("", PORT), MyRequestHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        sys.exit(0)
    except Exception as e:
        print(f"FATAL_KERNEL_ERROR: {e}")
        sys.exit(1)

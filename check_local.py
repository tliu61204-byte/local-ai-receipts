"""Linux/Windows browser smoke test: needs Playwright and Chromium, not shipped runtime requirements."""
import json, threading, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
import server

calls=[]
class MockOllama(BaseHTTPRequestHandler):
    def output(self,data):
        body=json.dumps(data).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path=='/api/tags':
            self.output({'models':[{'name':'local:test'},{'name':'qwen:cloud'},{'name':'qwen:latest-cloud'}]})
        else: self.output({'models':[{'name':'local:test','size_vram':4294967296,'context_length':4096}]})
    def do_POST(self):
        inp=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path=='/api/show':
            self.output({'model_info':{'general.architecture':'test'}})
        else:
            calls.append(inp)
            self.output({'response':server.EXPECTED,'done':True,'eval_count':120,
              'eval_duration':3_000_000_000,'prompt_eval_duration':500_000_000,'load_duration':100_000_000})

with ThreadingHTTPServer(('127.0.0.1',0),MockOllama) as m, ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as app:
    server.BASE=f'http://127.0.0.1:{m.server_port}'
    for svc in (m,app): threading.Thread(target=svc.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1280,'height':800},accept_downloads=True)
        errors=[]
        page.on('pageerror',lambda x: errors.append(str(x)))
        page.goto(Path('index.html').resolve().as_uri())
        assert page.locator('#run').is_disabled()
        page.locator('#demo').click()
        assert page.locator('#badge').inner_text()=='DEMO / 示例'
        with page.expect_download() as down: page.locator('#png').click()
        from PIL import Image
        down.value.save_as('../Local_AI_Receipts_DEMO.png')
        assert Image.open('../Local_AI_Receipts_DEMO.png').size==(1200,675)
        page.goto(f'http://127.0.0.1:{app.server_port}')
        page.wait_for_function("!document.querySelector('#run').disabled")
        assert page.locator('#model option').all_text_contents()==['local:test']
        assert not calls
        page.locator('#run').click()
        page.wait_for_function("document.querySelector('#badge').innerText==='LOCAL RUN'")
        assert page.locator('#rate').inner_text()=='40.0 t/s'
        assert page.locator('#check').inner_text()=='EXACT'
        assert calls[0]['options']['num_ctx']==4096
        with page.expect_download() as down: page.locator('#json').click()
        assert json.loads(Path(down.value.path()).read_text())['actual_context']==4096
        page.set_viewport_size({'width':375,'height':800})
        assert page.evaluate("document.documentElement.scrollWidth")<=375
        assert not errors,errors
        browser.close()
print('PASS offline, PNG dimensions, model filter, mock Ollama end-to-end, JSON export, mobile width')

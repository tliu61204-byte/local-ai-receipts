"""Local AI Receipts. Python 3.9+, standard library only."""
import json, time, urllib.request, webbrowser, argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = 'http://127.0.0.1:11434'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
PROMPT = """你在修订一段测试文稿。只输出改后的正文，不要标题、解释或额外结论。把“设备运行十分良好”改成“设备运行稳定”；把“本项目报告”改成“本次报告”。除此之外原字不动，包括数字、标点和引文。
原文：本项目报告记录了两轮空载测试。第一轮持续35分钟，第二轮持续42分钟，温度峰值为61.8℃。现场记录显示设备运行十分良好［1］。测试期间未验证满载性能。"""
EXPECTED = "本次报告记录了两轮空载测试。第一轮持续35分钟，第二轮持续42分钟，温度峰值为61.8℃。现场记录显示设备运行稳定［1］。测试期间未验证满载性能。"

def api(path, payload=None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(BASE + path, body, {'Content-Type':'application/json'})
    with OPENER.open(req, timeout=600 if body else 5) as response:
        return json.load(response)

def models():
    return [x['name'] for x in api('/api/tags').get('models',[]) if x.get('name') and ':' in x['name'] and not any(tag in x['name'].lower() for tag in ('-cloud', ':cloud')) and not x.get('remote_host') and not x.get('remote_model')]

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data, content='application/json; charset=utf-8'):
        packet = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',content)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"frame-ancestors 'none'")
        self.send_header('Content-Length',str(len(packet)))
        self.end_headers()
        try: self.wfile.write(packet)
        except (BrokenPipeError, ConnectionResetError): pass

    def host_ok(self):
        return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

    def do_GET(self):
        if not self.host_ok(): return self.reply(403,{'error':'Open the 127.0.0.1 address displayed in the terminal.'})
        if self.path == '/': return self.reply(200, Path(__file__).with_name('index.html').read_bytes(),'text/html; charset=utf-8')
        if self.path == '/models':
            try: return self.reply(200,{'models':models()})
            except (OSError,ValueError): return self.reply(503,{'error':'本机未连接到 Ollama。请先启动 Ollama，再点刷新。'})
        return self.reply(404, {'error':'Not found'})

    def do_POST(self):
        if not self.host_ok() or self.headers.get('Origin') != f'http://127.0.0.1:{self.server.server_port}' or self.headers.get('X-Local-Receipts') != '1':
            return self.reply(403,{'error':'Only the local panel can run this test.'})
        if self.path != '/run': return self.reply(404,{'error':'Not found'})
        try:
            length = int(self.headers.get('Content-Length','0'))
            if not 0 < length <= 4096: raise ValueError()
            item = json.loads(self.rfile.read(length))
            if not isinstance(item,dict) or not isinstance(item.get('model'),str): raise ValueError()
            context = item.get('context')
            if context not in (2048,4096,8192,16384): raise ValueError()
        except (ValueError,TypeError):
            return self.reply(400,{'error':'无效的测试参数。'})
        try:
            model = item['model']
            if model not in models(): return self.reply(400,{'error':'仅支持本机已安装的非云端标签；不会自动下载。'})
            metadata = api('/api/show', {'model':model})
            if metadata.get('remote_host') or metadata.get('remote_model') or not metadata.get('model_info'):
                return self.reply(400,{'error':'无法确认该模型具备本地权重，测试未发送。'})
            t = time.perf_counter()
            response = api('/api/generate',{'model':model,'prompt':PROMPT,'stream':False,
                'options':{'num_ctx':context,'temperature':0,'seed':17,'num_predict':512}})
            elapsed = time.perf_counter()-t
            if not response.get('done'): raise ValueError('incomplete')
            answer = response.get('response','').strip()
            result = {k:response.get(k) for k in ('load_duration','prompt_eval_duration','eval_duration','total_duration','prompt_eval_count','eval_count','done_reason')}
            try:
                loaded = next((x for x in api('/api/ps').get('models',[]) if x.get('name')==model),{})
                size, vram = loaded.get('size'), loaded.get('size_vram')
                result['ollama_vram_bytes'] = vram if isinstance(vram,int) else None
                result['ollama_loaded_bytes'] = size if isinstance(size,int) else None
                result['actual_context'] = loaded.get('context_length')
            except (OSError,ValueError): pass
            result.update(model=model,context=context,wall=elapsed,answer=answer,expected=EXPECTED,exact=answer==EXPECTED,kind='live')
            return self.reply(200,result)
        except (OSError,ValueError,TypeError):
            return self.reply(502,{'error':'Ollama 测试未完成。请查看 Ollama 日志或用更短的上下文重试。'})

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--no-open',action='store_true')
    args=p.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as s:
        addr=f'http://127.0.0.1:{s.server_port}'
        print('Local AI Receipts:',addr,flush=True)
        if not args.no_open: webbrowser.open(addr)
        try: s.serve_forever()
        except KeyboardInterrupt: pass

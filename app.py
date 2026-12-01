import json, os, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OLLAMA = os.getenv("OLLAMA_URL", "http://ollama:11434")
MODEL = os.getenv("MODEL", "qwen2.5:0.5b")

PAGE = b"""<!doctype html><meta charset="utf-8"><title>Sandbox Chat</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:sans-serif;max-width:700px;margin:auto;padding:1em}
#log div{white-space:pre-wrap;padding:.6em;margin:.4em 0;border-radius:8px;background:#eee}
#log .user{background:#d6e8ff}form{display:flex;gap:.5em}input{flex:1;padding:.6em}</style>
<h2>Sandbox Chat</h2><div id="log"></div>
<form id="f"><input id="q" autocomplete="off" placeholder="Ask something" required><button>Send</button></form>
<script>
const history=[];
function add(c,t){const d=document.createElement('div');d.className=c;d.textContent=t;log.appendChild(d);return d}
f.onsubmit=async e=>{e.preventDefault();const text=q.value;q.value='';add('user',text);
history.push({role:'user',content:text});const out=add('bot','thinking...');const b=f.querySelector('button');b.disabled=true;
try{const r=await fetch('/chat',{method:'POST',body:JSON.stringify({messages:history.slice(-8)})});
const d=await r.json();if(!r.ok)throw new Error(d.error);out.textContent=d.reply;history.push({role:'assistant',content:d.reply})}
catch(err){out.textContent='Error: '+err.message;history.pop()}b.disabled=false};
</script>"""

class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            self.send(200, b'{"ok":true}')
        elif self.path == "/":
            self.send(200, PAGE, "text/html; charset=utf-8")
        else:
            self.send(404, b'{"error":"not found"}')

    def do_POST(self):
        if self.path != "/chat":
            return self.send(404, b'{"error":"not found"}')
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > 20000:
                return self.send(413, b'{"error":"message too long"}')
            messages = json.loads(self.rfile.read(size))["messages"]
            payload = {"model": MODEL, "messages": messages, "stream": False,
                       "options": {"num_predict": 200}}
            req = urllib.request.Request(OLLAMA + "/api/chat", json.dumps(payload).encode(),
                                         {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=110) as r:
                reply = json.load(r)["message"]["content"]
            self.send(200, json.dumps({"reply": reply}).encode())
        except Exception as e:
            self.send(502, json.dumps({"error": str(e)}).encode())

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()

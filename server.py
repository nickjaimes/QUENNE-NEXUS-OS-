#!/usr/bin/env python3
"""QUENNE NEXUS local runtime. Unprivileged, loopback-only, Python standard library."""
import json, os, platform, pathlib, urllib.request, urllib.error, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent
PORT = 8765
OLLAMA = "http://127.0.0.1:11434"
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ALLOWED_ORIGINS = {f"http://{h}" for h in ALLOWED_HOSTS}
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT / "web"),**kwargs)
    def end_headers(self):
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        super().end_headers()
    def reply(self,obj,code=200):
        data=json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
    def authorized(self):
        return self.headers.get("Host") in ALLOWED_HOSTS and self.headers.get("Origin") in (None,*ALLOWED_ORIGINS)
    def ollama(self,path,payload=None,timeout=5):
        req=urllib.request.Request(OLLAMA+path,data=json.dumps(payload).encode() if payload is not None else None,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=timeout) as response:
            raw=response.read(8_000_001)
            if len(raw)>8_000_000: raise ValueError("Response too large")
            return json.loads(raw)
    def do_GET(self):
        if not self.authorized(): return self.reply({"error":"Forbidden origin or host"},403)
        path=urlparse(self.path).path
        if path=="/api/status":
            try: total=round(os.sysconf("SC_PAGE_SIZE")*os.sysconf("SC_PHYS_PAGES")/2**30,2)
            except (ValueError,OSError,AttributeError): total=None
            try: load=list(os.getloadavg())
            except (OSError,AttributeError): load=None
            try: uptime=float(pathlib.Path("/proc/uptime").read_text().split()[0])
            except (OSError,ValueError): uptime=None
            return self.reply({"runtime":"nexus-local","platform":platform.system()+" "+platform.release(),"architecture":platform.machine(),"cpus":os.cpu_count(),"memory_gib":total,"load_average":load,"uptime_seconds":uptime})
        if path=="/api/models":
            try: return self.reply({"models":[m["name"] for m in self.ollama("/api/tags").get("models",[]) if "name" in m]})
            except (OSError,ValueError,KeyError): return self.reply({"models":[],"error":"Ollama not reachable"})
        if path.startswith("/api/"): return self.reply({"error":"Not found"},404)
        return super().do_GET()
    def do_POST(self):
        if not self.authorized() or self.headers.get("Origin") not in ALLOWED_ORIGINS: return self.reply({"error":"Forbidden origin or host"},403)
        if urlparse(self.path).path!="/api/chat": return self.reply({"error":"Not found"},404)
        if self.headers.get_content_type()!="application/json": return self.reply({"error":"Expected JSON"},415)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=65536: return self.reply({"error":"Request too large or empty"},413)
            data=json.loads(self.rfile.read(size)); model=data.get("model"); prompt=data.get("prompt")
            if not isinstance(model,str) or not isinstance(prompt,str) or not 1<=len(prompt)<=16000: return self.reply({"error":"Invalid model or prompt"},400)
            allowed=[m.get("name") for m in self.ollama("/api/tags").get("models",[])]
            if model not in allowed: return self.reply({"error":"Model not installed locally"},400)
            result=self.ollama("/api/chat",{"model":model,"messages":[{"role":"user","content":prompt}],"stream":False,"options":{"num_predict":1024}},timeout=180)
            return self.reply({"text":result.get("message",{}).get("content","")})
        except (OSError,ValueError,AttributeError,KeyError) as e: return self.reply({"error":"Local inference failed: "+str(e)},502)
if __name__=="__main__":
    print(f"QUENNE NEXUS OS running at http://127.0.0.1:{PORT} (Ctrl+C to stop)",flush=True)
    ThreadingHTTPServer(("127.0.0.1",PORT),Handler).serve_forever()

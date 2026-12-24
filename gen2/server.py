#!/usr/bin/env python3
"""NEXUS GEN II Alpha. Run locally; no sudo, no arbitrary commands."""
import argparse
import hmac
import json
import secrets
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from engine import Engine, OllamaAdapter, PolicyError
from telemetry import Telemetry
from planner import load_profiles, PlanningError
from resilience import Journal, StorageError
from mesh import load_mesh, MeshError
from hardware import Hardware
from monitor import HealthMonitor

ROOT = Path(__file__).resolve().parent / "web"
ASSETS = {"/":("index.html","text/html; charset=utf-8"),"/index.html":("index.html","text/html; charset=utf-8"),
          "/app.js":("app.js","text/javascript; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8")}

class NexusServer(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, port=8766, allowed_models=(), token=None, engine=None, profiles=None, journal=None, mesh=None):
        self.token = token or secrets.token_urlsafe(24)
        self.telemetry = Telemetry()
        self.hardware=Hardware()
        self.engine = engine or Engine(self.telemetry, OllamaAdapter(allowed_models), profiles=profiles,journal=journal,mesh=mesh)
        self.slots = threading.BoundedSemaphore(12)
        super().__init__(("127.0.0.1",port), Handler)
        actual = self.server_port
        self.hosts = {f"127.0.0.1:{actual}",f"localhost:{actual}"}
        self.monitor=HealthMonitor(Telemetry(),self.engine)
    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            try: request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")
            except OSError: pass
            self.shutdown_request(request); return
        try: super().process_request(request,client_address)
        except Exception:
            self.slots.release(); raise
    def process_request_thread(self, request, client_address):
        try: super().process_request_thread(request,client_address)
        finally: self.slots.release()
    def server_close(self):
        if getattr(self,"monitor",None):self.monitor.close()
        self.engine.close()
        super().server_close()

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()
    def log_message(self,fmt,*args):
        # Avoid recording authorization headers, prompts or URLs in console logs.
        return
    def _headers(self,code,mime,size):
        self.send_response(code)
        for k,v in {"Content-Type":mime,"Content-Length":str(size),"Cache-Control":"no-store",
                    "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY",
                    "Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"}.items():
            self.send_header(k,v)
        self.end_headers()
    def reply(self,obj,status=200):
        body=json.dumps(obj,allow_nan=False,ensure_ascii=False).encode()
        self._headers(status,"application/json; charset=utf-8",len(body))
        self.wfile.write(body)
    def _valid_origin(self,post=False):
        host=self.headers.get("Host"); origin=self.headers.get("Origin")
        return host in self.server.hosts and (origin == "http://"+host or (origin is None and not post))
    def _authorize(self,post=False):
        if not self._valid_origin(post):
            raise PolicyError("Host or origin rejected.",403)
        supplied=self.headers.get("Authorization","")
        # The operator copies a per-launch token from the local terminal; never put it in a URL.
        if not hmac.compare_digest(supplied.encode(),("Bearer "+self.server.token).encode()):
            raise PolicyError("Local session token required.",401)
    def _json_body(self):
        if self.headers.get_content_type()!="application/json":
            raise PolicyError("Expected JSON.",415)
        if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
            raise PolicyError("Exactly one Content-Length and no transfer encoding required.")
        try: size=int(self.headers.get("Content-Length","0"))
        except ValueError: raise PolicyError("Invalid length.")
        if not 0<size<=32768: raise PolicyError("Body too large or empty.",413)
        try:
            raw=self.rfile.read(size)
            if len(raw)!=size: raise PolicyError("Incomplete request.")
            data=json.loads(raw)
        except (ValueError,UnicodeError,socket.timeout): raise PolicyError("Invalid request JSON.")
        if not isinstance(data,dict): raise PolicyError("JSON object required.")
        return data
    def do_GET(self):
        try:
            path=urlsplit(self.path).path
            if not self._valid_origin(): raise PolicyError("Host or origin rejected.",403)
            if path in ASSETS:
                name,mime=ASSETS[path]; data=(ROOT/name).read_bytes()
                self._headers(200,mime,len(data)); self.wfile.write(data); return
            self._authorize()
            eng=self.server.engine
            if path=="/api/v2/status": return self.reply({"version":"0.2.0-beta.3","mode":"local","ollama_enabled":bool(eng.adapter.allowed),"offline_verified":False,"max_queue":4,"policy_version":"gen2-beta-3"})
            if path=="/api/v2/watchdog":return self.reply(self.server.monitor.status())
            if path=="/api/v2/hardware":return self.reply(self.server.hardware.sample())
            if path=="/api/v2/mesh": return self.reply({"enabled":eng.mesh is not None,"nodes":eng.mesh.status() if eng.mesh else []})
            if path=="/api/v2/adaptive": return self.reply(eng.admission())
            if path=="/api/v2/telemetry": return self.reply(eng.telemetry.sample())
            if path=="/api/v2/jobs": return self.reply({"jobs":eng.list_jobs()})
            if path.startswith("/api/v2/jobs/"):
                return self.reply(eng.get_job(path.rsplit("/",1)[1]))
            if path=="/api/v2/audit":
                events=eng.audit()
                return self.reply({"events":events,"durable":eng.health()["durable"]})
            if path=="/api/v2/health": return self.reply(eng.health())
            if path=="/api/v2/checkpoints":
                checkpoints=eng.checkpoints()
                return self.reply({"checkpoints":checkpoints,"durable":eng.health()["durable"],"replay_enabled":False})
            if path=="/api/v2/models":
                try: return self.reply({"models":eng.adapter.models(),"offline_verified":False})
                except Exception: return self.reply({"models":[],"error":"Allowlisted Ollama backend unavailable.","offline_verified":False},502)
            raise PolicyError("Unknown route.",404)
        except PolicyError as e: self.reply({"error":str(e)},e.status)
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception: self.reply({"error":"Operation unavailable."},500)
    def do_POST(self):
        try:
            self._authorize(post=True)
            data=self._json_body(); path=urlsplit(self.path).path; eng=self.server.engine
            if path=="/api/v2/jobs":
                if set(data)!={"operation","parameters"}: raise PolicyError("Expected operation and parameters.")
                return self.reply(eng.propose(data["operation"],data["parameters"]),201)
            if path=="/api/v2/mesh/discover":
                if data:raise PolicyError("Discovery requires empty object.")
                if eng.mesh is None:raise PolicyError("Mesh disabled.",403)
                try:return self.reply({"enabled":True,"nodes":eng.mesh.discover()})
                except MeshError as exc:raise PolicyError(str(exc),409)
            if path=="/api/v2/plan":
                if set(data)!={"kind","request"}: raise PolicyError("Expected kind and request.")
                return self.reply(eng.plan(data["kind"],data["request"]),201)
            parts=path.split("/")
            if len(parts)==6 and parts[1:4]==["api","v2","jobs"]:
                if parts[5]=="approve":
                    if set(data)!={"digest"}: raise PolicyError("Expected proposal digest.")
                    return self.reply(eng.approve(parts[4],data["digest"]))
                if parts[5]=="replan":
                    if data:raise PolicyError("Replan requires empty object.")
                    return self.reply(eng.replan(parts[4]),201)
                if parts[5]=="cancel":
                    if data: raise PolicyError("Cancel takes an empty object.")
                    return self.reply(eng.cancel(parts[4]))
            raise PolicyError("Unknown route.",404)
        except PolicyError as e: self.reply({"error":str(e)},e.status)
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception: self.reply({"error":"Operation unavailable."},500)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8766)
    parser.add_argument("--allow-model",action="append",default=[],help="Exact locally installed Ollama model identifier; repeat to allow multiple. Verify model backend privacy separately.")
    parser.add_argument("--model-profiles",help="Local JSON model resource/quality estimates. Optional; requires --allow-model.")
    parser.add_argument("--state-dir",default=str(Path.home()/".local/state/quenne-nexus/gen2"),
                        help="Private local checkpoint/audit directory (default under home).")
    parser.add_argument("--volatile",action="store_true",help="Disable persistent journal; session-only audit.")
    parser.add_argument("--mesh-config",help="Opt-in local JSON enrollment and TLS configuration.")
    args=parser.parse_args()
    if not 1024<=args.port<=65535: parser.error("Choose an unprivileged TCP port 1024–65535.")
    try: profiles=load_profiles(args.model_profiles,set(args.allow_model))
    except (OSError,ValueError,PlanningError) as exc: parser.error(str(exc))
    try: mesh=load_mesh(args.mesh_config) if args.mesh_config else None
    except (OSError,ValueError,MeshError):parser.error("Invalid mesh enrollment or TLS configuration.")
    try: journal=None if args.volatile else Journal(args.state_dir)
    except StorageError as exc: parser.error(str(exc))
    try:
        with NexusServer(args.port,args.allow_model,profiles=profiles,journal=journal,mesh=mesh) as server:
            print(f"NEXUS GEN II Beta: http://127.0.0.1:{server.server_port}\nLocal session token: {server.token}\nPaste the token into the console. Keep this terminal private. Ctrl+C to stop.",flush=True)
            try: server.serve_forever()
            except KeyboardInterrupt: pass
    finally:
        if journal is not None: journal.close()
if __name__=="__main__": main()

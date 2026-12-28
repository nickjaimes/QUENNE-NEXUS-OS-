"""Opt-in, explicitly enrolled, mutually authenticated research CPU nodes."""
import concurrent.futures
import hashlib
import http.client
import ipaddress
import json
import math
from pathlib import Path
import re
import ssl
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from planner import cpu_plan, cpu_limit, memory_budget, validate_profiles, PlanningError
from hardware import Hardware
from resilience import cpu_trial
from telemetry import Telemetry

PROTOCOL="nexus-mesh-v1"
PRIVATE=[ipaddress.ip_network(x) for x in ("127.0.0.0/8","10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")]
class MeshError(Exception):pass

def private_ip(value):
    if not isinstance(value,str):raise MeshError("Expected a private IPv4 string.")
    try: addr=ipaddress.IPv4Address(value)
    except (ValueError,TypeError): raise MeshError("Only explicit private IPv4 literals are supported.") from None
    if not any(addr in network for network in PRIVATE):
        raise MeshError("Only private IPv4 or loopback addresses are supported.")
    return str(addr)

def name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}",value):
        raise MeshError("Invalid node identifier.")
    return value

def fingerprint(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-f]{64}",value):
        raise MeshError("Expected lowercase SHA-256 certificate fingerprint.")
    return value

def tls_context(ca,cert,key,server=False):
    ctx=ssl.create_default_context(ssl.Purpose.CLIENT_AUTH if server else ssl.Purpose.SERVER_AUTH,cafile=str(ca))
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.verify_mode=ssl.CERT_REQUIRED
    ctx.load_cert_chain(str(cert),str(key))
    return ctx

def load_mesh(path):
    base=Path(path).expanduser().resolve()
    with base.open("rb") as f: raw=f.read(65537)
    if len(raw)>65536:raise MeshError("Mesh config too large.")
    cfg=json.loads(raw)
    if not isinstance(cfg,dict) or set(cfg)!={"ca","cert","key","nodes"}:
        raise MeshError("Expected ca, cert, key and nodes.")
    if any(not isinstance(cfg[k],str) or not cfg[k] for k in ("ca","cert","key")):
        raise MeshError("Expected local TLS file paths.")
    ctx=tls_context(*(base.parent/cfg[k] for k in ("ca","cert","key")))
    return Mesh(cfg["nodes"],ctx)

class Mesh:
    def __init__(self,nodes,context):
        if not isinstance(nodes,list) or not 1<=len(nodes)<=4:
            raise MeshError("Enroll 1–4 nodes explicitly.")
        self.context=context;self.nodes={};self.cache={};self.lock=threading.Lock()
        self.probe_lock=threading.Lock()
        for entry in nodes:
            if not isinstance(entry,dict) or set(entry) not in ({"id","host","port","fingerprint"},{"id","host","port","fingerprint","allow_inference"}):
                raise MeshError("Each node requires id, host, port and fingerprint.")
            ident=name(entry["id"]);host=private_ip(entry["host"]);pin=fingerprint(entry["fingerprint"])
            port=entry["port"]
            if type(port) is not int or not 1024<=port<=65535 or ident in self.nodes:
                raise MeshError("Invalid port or duplicate node.")
            if any((n["host"],n["port"])==(host,port) or n["fingerprint"]==pin for n in self.nodes.values()):
                raise MeshError("Duplicate node endpoint or certificate identity.")
            allow=entry.get("allow_inference",False)
            if type(allow) is not bool:raise MeshError("allow_inference must be boolean.")
            self.nodes[ident]={"host":host,"port":port,"fingerprint":pin,"allow_inference":allow}

    def _request(self,ident,path,body=None):
        node=self.nodes.get(ident)
        if node is None:raise MeshError("Unknown enrolled node.")
        conn=http.client.HTTPSConnection(node["host"],node["port"],context=self.context,timeout=75 if path=="/v1/infer" else 8 if body is not None else 5)
        try:
            conn.connect()
            if not hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()==node["fingerprint"]:
                raise MeshError("Node certificate pin mismatch.")
            encoded=None if body is None else json.dumps(body,separators=(",",":")).encode()
            conn.request("GET" if body is None else "POST",path,body=encoded,headers={"Content-Type":"application/json"} if body is not None else {})
            r=conn.getresponse()
            limit=65536 if path=="/v1/infer" else 32768
            data=r.read(limit+1)
            if r.status!=200 or len(data)>limit:
                raise MeshError("Node rejected request or returned oversized response.")
            result=json.loads(data)
            if not isinstance(result,dict) or result.get("node")!=ident or result.get("protocol")!=PROTOCOL:
                raise MeshError("Node identity or protocol mismatch.")
            return result
        except (OSError,ValueError,http.client.HTTPException) as exc:
            raise MeshError("Authenticated node connection failed; outcome may be unknown.") from None
        finally:conn.close()

    def _probe(self,ident):
        try:
            result=self._request(ident,"/v1/status")
            cpu=result.get("cpu_percent")
            if (cpu is not None and (type(cpu) not in (int,float) or not math.isfinite(cpu) or not 0<=cpu<=100)) or type(result.get("busy")) is not bool:
                raise MeshError("Malformed node telemetry.")
            mem=result.get("available_memory_bytes")
            if mem is not None and (type(mem) is not int or mem<0):raise MeshError("Malformed memory telemetry.")
            total=result.get("total_memory_bytes")
            if total is not None and (type(total) is not int or total<=0 or mem is not None and mem>total):raise MeshError("Malformed total memory.")
            hardware=result.get("hardware",{})
            if not isinstance(hardware,dict):raise MeshError("Malformed hardware.")
            power=hardware.get("package_power_w")
            if power is not None and (type(power) not in (float,int) or not math.isfinite(power) or not 0<=power<=100000):raise MeshError("Malformed power.")
            device_count=hardware.get("pci_candidate_count",0)
            if type(device_count) is not int or not 0<=device_count<=32:raise MeshError("Malformed hardware count.")
            hint_counts=hardware.get("kernel_device_hint_counts")
            if hint_counts is not None:
                if not isinstance(hint_counts,dict) or set(hint_counts)!={"drm_render","compute_accelerator"} or any(type(v) is not int or not 0<=v<=32 for v in hint_counts.values()):
                    raise MeshError("Malformed kernel device hints.")
            profiles=result.get("model_profiles",{})
            if not isinstance(profiles,dict):raise MeshError("Malformed profiles.")
            if any(not isinstance(k,str) or not 1<=len(k)<=128 for k in profiles):raise MeshError("Invalid profile model identifier.")
            try:profiles=validate_profiles(profiles,profiles.keys())
            except PlanningError:raise MeshError("Malformed profiles.") from None
            if not self.nodes[ident]["allow_inference"]:profiles={}
            return {"id":ident,"online":True,"cpu_percent":cpu,"available_memory_bytes":mem,"total_memory_bytes":total,
                    "busy":result["busy"],"observed_at":time.time(),"model_profiles":profiles,
                    "package_power_w":power,"pci_candidate_count":device_count,
                    "kernel_device_hint_counts":hint_counts}
        except MeshError:
            return {"id":ident,"online":False,"cpu_percent":None,"available_memory_bytes":None,"busy":None,"observed_at":time.time()}

    def discover(self):
        if not self.probe_lock.acquire(blocking=False):
            raise MeshError("Discovery already in progress.")
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                results=list(pool.map(self._probe,self.nodes))
            with self.lock:self.cache={x["id"]:x for x in results}
            return results
        finally:self.probe_lock.release()

    def status(self):
        with self.lock:
            return [dict(self.cache.get(i,{"id":i,"online":None,"cpu_percent":None,"available_memory_bytes":None,"busy":None,"observed_at":None})) for i in self.nodes]

    def plan(self,milliseconds,exclude=None):
        if type(milliseconds) is not int or not 100<=milliseconds<=1000:
            raise MeshError("Expected trial duration 100–1000 integer ms.")
        candidates=[]
        for node in self.discover():
            if not node["online"] or node["busy"] or node["id"]==exclude:continue
            try: params,guard=cpu_plan(node,milliseconds)
            except PlanningError:continue
            candidates.append((params["milliseconds"],node["cpu_percent"],node["id"],guard))
        if not candidates:raise MeshError("No authenticated idle node with usable CPU telemetry. Discover and try again.")
        duration,cpu,ident,guard=min(candidates,key=lambda x:(-x[0],x[1],x[2]))
        return {"node":ident,"milliseconds":duration,"requested_ms":milliseconds,
                "node_fingerprint":self.nodes[ident]["fingerprint"],"observed_cpu_percent":cpu,"protocol":PROTOCOL}

    def plan_model(self,prompt,strategy,exclude=None):
        if not isinstance(prompt,str) or not 1<=len(prompt)<=4000 or strategy not in ("fast","balanced","quality","energy"):
            raise MeshError("Expected 1–4000 character prompt and supported strategy.")
        candidates=[]
        for n in self.discover():
            if not n["online"] or n["busy"] or n["id"]==exclude or not self.nodes[n["id"]]["allow_inference"]:continue
            try:
                cpu_limit(n)
                budget,_=memory_budget({"memory":{"total_bytes":n["total_memory_bytes"],"available_bytes":n["available_memory_bytes"]}})
            except PlanningError:continue
            if strategy=="energy" and n["package_power_w"] is None:continue
            for model,p in n["model_profiles"].items():
                mem,quality=p["estimated_memory_mib"],p["quality_rank"]
                if mem>budget:continue
                if strategy=="fast": score=(mem,-quality)
                elif strategy=="quality":score=(-quality,mem)
                elif strategy=="energy":score=(n["package_power_w"],mem,-quality)
                else:score=(mem-2048*quality,)
                score+= (n["cpu_percent"],n["id"],model)
                candidates.append((score,n,model,p,budget))
        if not candidates:raise MeshError("No eligible opted-in installed model fits reported resources and strategy.")
        _,n,model,p,budget=min(candidates,key=lambda c:c[0])
        return {"node":n["id"],"node_fingerprint":self.nodes[n["id"]]["fingerprint"],"protocol":PROTOCOL,
                "model":model,"prompt":prompt,"strategy":strategy,"estimated_memory_mib":p["estimated_memory_mib"],
                "quality_rank":p["quality_rank"],"available_budget_mib":budget,"observed_cpu_percent":n["cpu_percent"],
                "observed_package_power_w":n["package_power_w"],"offline_verified":False}

    def run_model(self,params,task_id):
        n=self.nodes.get(params["node"])
        if not n or not n["allow_inference"] or n["fingerprint"]!=params["node_fingerprint"] or params["protocol"]!=PROTOCOL:
            raise MeshError("Approved node identity or inference consent changed.")
        body={k:params[k] for k in ("model","prompt","estimated_memory_mib","quality_rank")}
        body.update(task_id=task_id,expires_at=int(time.time())+25)
        result=self._request(params["node"],"/v1/infer",body)
        payload=result.get("result")
        if result.get("task_id")!=task_id or not isinstance(payload,dict) or payload.get("model")!=params["model"] or not isinstance(payload.get("text"),str) or len(payload["text"])>4096:
            raise MeshError("Remote inference response invalid; no retry.")
        return {"node":params["node"],"model":params["model"],"text":payload["text"],
                "execution_mode":"authenticated_remote_model_report","offline_verified":False,
                "note":"Trusted-node reported inference; backend privacy and accelerator execution unverified."}

    def run(self,params,task_id):
        node=self.nodes.get(params["node"])
        if not node or node["fingerprint"]!=params["node_fingerprint"] or params.get("protocol")!=PROTOCOL:
            raise MeshError("Approved node identity changed.")
        result=self._request(params["node"],"/v1/trial",{"task_id":task_id,"milliseconds":params["milliseconds"],"expires_at":int(time.time())+25})
        payload=result.get("result")
        if result.get("task_id")!=task_id or not isinstance(payload,dict) or type(payload.get("iterations")) is not int or payload["iterations"]<=0:
            raise MeshError("Invalid remote result; no retry.")
        elapsed=payload.get("elapsed_ms")
        if type(elapsed) not in (float,int) or not math.isfinite(elapsed) or elapsed<=0:raise MeshError("Invalid remote result.")
        return {"node":params["node"],"remote_task_id":task_id,"iterations":payload["iterations"],"elapsed_ms":elapsed,
                "execution_mode":"authenticated_remote_report","note":"Reported trusted-node result; not independently attested."}

class NodeServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,host,port,ident,context,coordinator_pin,telemetry=None,runner=None,adapter=None,profiles=None,hardware=None):
        self.ident=name(ident);self.context=context;self.pin=fingerprint(coordinator_pin)
        self.telemetry=telemetry or Telemetry();self.runner=runner or cpu_trial
        self.hardware=hardware or Hardware()
        self.adapter=adapter
        self.profiles=validate_profiles(profiles or {},adapter.allowed if adapter else ())
        self.slots=threading.BoundedSemaphore(6);self.busy=threading.Lock()
        self.replay={};self.replay_lock=threading.Lock()
        super().__init__((private_ip(host),port),NodeHandler)

    def process_request(self,request,client_address):
        if not self.slots.acquire(False):
            self.shutdown_request(request);return
        try:super().process_request(request,client_address)
        except Exception:self.slots.release();raise

    def process_request_thread(self,request,client_address):
        conn=request
        try:
            request.settimeout(8)
            conn=self.context.wrap_socket(request,server_side=True)
            peer=hashlib.sha256(conn.getpeercert(binary_form=True)).hexdigest()
            if peer!=self.pin:return
            self.finish_request(conn,client_address)
        except (OSError,ValueError):pass
        finally:
            self.shutdown_request(conn)
            self.slots.release()

    def _reserve_id(self,body):
        ident=body["task_id"];expires=body["expires_at"]
        if not isinstance(ident,str) or len(ident)!=36:raise MeshError("Invalid task identifier.")
        try:
            if str(uuid.UUID(ident))!=ident:raise ValueError()
        except ValueError:raise MeshError("Invalid task identifier.") from None
        now=time.time()
        if type(expires) is not int or not now<expires<=now+30:raise MeshError("Invalid expiry.")
        if not self.busy.acquire(False):raise MeshError("Node busy.")
        try:
            with self.replay_lock:
                self.replay={k:v for k,v in self.replay.items() if v>now}
                if ident in self.replay or len(self.replay)>=128:raise MeshError("Duplicate task or replay cache full.")
                self.replay[ident]=expires
        except Exception:
            self.busy.release();raise
        return ident

    def reserve(self,body):
        if set(body)!={"task_id","milliseconds","expires_at"}:raise MeshError("Unexpected request fields.")
        duration=body["milliseconds"]
        if type(duration) is not int or not 100<=duration<=1000:raise MeshError("Invalid duration.")
        ident=self._reserve_id(body)
        try:
            if duration>cpu_limit(self.telemetry.sample()):raise MeshError("Node resource pressure changed.")
        except Exception:self.busy.release();raise
        return ident,duration

    def available_profiles(self):
        if not self.adapter or not self.profiles:return {}
        try:installed=set(self.adapter.models())
        except Exception:return {}
        return {k:v for k,v in self.profiles.items() if k in installed}

    def reserve_model(self,body):
        if set(body)!={"task_id","expires_at","model","prompt","estimated_memory_mib","quality_rank"}:
            raise MeshError("Unexpected inference fields.")
        model,prompt=body["model"],body["prompt"]
        if not isinstance(model,str) or not isinstance(prompt,str) or not 1<=len(prompt)<=4000 or model not in self.profiles:
            raise MeshError("Model or prompt not permitted.")
        p=self.profiles[model]
        if any(type(body[k]) is not int or body[k]!=p[k] for k in ("estimated_memory_mib","quality_rank")):
            raise MeshError("Profile changed.")
        ident=self._reserve_id(body)
        try:
            if model not in self.available_profiles():raise MeshError("Model no longer installed.")
            sample=self.telemetry.sample();cpu_limit(sample);budget,_=memory_budget(sample)
            if p["estimated_memory_mib"]>budget:raise MeshError("Memory pressure changed.")
        except Exception:self.busy.release();raise
        return ident,model,prompt

class NodeHandler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,data):
        body=json.dumps({"node":self.server.ident,"protocol":PROTOCOL,**data},allow_nan=False).encode()
        self.send_response(status);self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store")
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.path!="/v1/status":return self.reply(404,{"error":"Unknown path."})
        try:
            sample=self.server.telemetry.sample()
            hw=self.server.hardware.sample()
            kernel=hw.get("kernel_device_candidates")
            hints=None if not isinstance(kernel,dict) else {
                k:len(kernel.get(k,[])) for k in ("drm_render","compute_accelerator")}
            self.reply(200,{"cpu_percent":sample.get("cpu_percent"),"available_memory_bytes":sample.get("memory",{}).get("available_bytes"),
                "total_memory_bytes":sample.get("memory",{}).get("total_bytes"),"busy":self.server.busy.locked(),
                "hardware":{"package_power_w":hw["package_power_w"],"pci_candidate_count":len(hw["pci_candidates"]),
                            "kernel_device_hint_counts":hints},
                "model_profiles":self.server.available_profiles()})
        except Exception:self.reply(503,{"error":"Node telemetry unavailable."})
    def do_POST(self):
        if self.path not in ("/v1/trial","/v1/infer"):return self.reply(404,{"error":"Unknown path."})
        inference=self.path=="/v1/infer"
        try:
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length",[]))!=1:
                raise MeshError("Expected a length-delimited JSON body.")
            length=int(self.headers["Content-Length"])
            if not 0<length<=(32768 if inference else 4096):raise MeshError("Invalid body size.")
            body=json.loads(self.rfile.read(length))
            if not isinstance(body,dict):raise MeshError("Expected object.")
            if inference:ident,model,prompt=self.server.reserve_model(body)
            else:ident,duration=self.server.reserve(body)
        except (ValueError,MeshError,PlanningError,OSError):
            return self.reply(409,{"error":"Request rejected by node policy."})
        try:
            if inference:
                response=self.server.adapter.chat(model,prompt)
                if not isinstance(response,dict) or not isinstance(response.get("text"),str):raise MeshError("Invalid model response.")
                result={"model":model,"text":response["text"][:4096],"offline_verified":False}
            else:result=self.server.runner(duration,threading.Event())
            self.reply(200,{"task_id":ident,"result":result})
        except Exception:
            try:self.reply(503,{"error":"Trial failed; no retry."})
            except OSError:pass
        finally:self.server.busy.release()

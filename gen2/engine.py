"""GEN II bounded policy service and job queue. No shell, root, or arbitrary tools."""
import copy
import hashlib
import json
import queue
import threading
import time
import uuid
from collections import deque
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

from resilience import cpu_trial, WorkerError
from mesh import MeshError
from research import quantum, neuromorphic
from quadra import validate as validate_quadra, run as run_quadra
from planner import PlanningError, validate_profiles, cpu_plan, model_plan, recheck

class PolicyError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class OllamaAdapter:
    """Explicitly opted-in local endpoint; does not establish backend offline status."""
    def __init__(self, models=()):
        self.allowed = frozenset(models)
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def request(self, path, payload=None, timeout=4):
        if not self.allowed:
            raise PolicyError("Ollama disabled; provision an explicitly allowed model.", 403)
        if path not in ("/api/tags", "/api/chat"):
            raise PolicyError("Unsupported model operation.", 403)
        request = Request("http://127.0.0.1:11434"+path,
                          data=json.dumps(payload).encode() if payload is not None else None,
                          headers={"Content-Type": "application/json"})
        with self.opener.open(request, timeout=timeout) as response:
            data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise PolicyError("Model response exceeded read limit.", 502)
        return json.loads(data)

    def models(self):
        if not self.allowed:
            return []
        result = self.request("/api/tags")
        if not isinstance(result, dict) or not isinstance(result.get("models"), list):
            raise PolicyError("Malformed model inventory.", 502)
        return sorted({x["name"] for x in result["models"] if isinstance(x, dict)
                       and isinstance(x.get("name"), str) and x["name"] in self.allowed})

    def chat(self, model, prompt):
        if model not in self.models():
            raise PolicyError("Model is not installed and explicitly allowlisted.", 403)
        result = self.request("/api/chat", {"model": model, "messages": [{"role": "user", "content": prompt}],
                                            "stream": False, "options": {"num_predict": 512}}, 60)
        if not isinstance(result, dict) or not isinstance(result.get("message"), dict):
            raise PolicyError("Malformed inference response.", 502)
        text = result["message"].get("content")
        if not isinstance(text, str):
            raise PolicyError("Malformed inference text.", 502)
        return {"text": text[:65536], "backend": "configured-loopback-ollama",
                "offline_verified": False, "model": model}

    def benchmark(self,model):
        if model not in self.models():raise PolicyError("Model is not installed and allowlisted.",403)
        start=time.monotonic()
        raw=self.request("/api/chat",{"model":model,"messages":[{"role":"user","content":"List three colors separated by commas."}],
                         "stream":False,"options":{"num_predict":64}},60)
        elapsed=time.monotonic()-start
        if not isinstance(raw,dict) or not isinstance(raw.get("message"),dict) or not isinstance(raw["message"].get("content"),str):
            raise PolicyError("Malformed benchmark response.",502)
        count=raw.get("eval_count");duration=raw.get("eval_duration")
        count=count if type(count) is int and 0<=count<=10000000 else None
        duration=duration if type(duration) is int and 0<duration<=10**15 else None
        return {"model":model,"wall_seconds":round(elapsed,4),"backend_eval_count":count,
                "backend_eval_duration_ns":duration,"backend_tokens_per_second":round(count/(duration/1e9),3) if count is not None and duration else None,
                "mode":"single_fixed_prompt_observation","offline_verified":False,"comparison_validated":False}

def digest(operation, params):
    return hashlib.sha256(json.dumps({"operation":operation,"parameters":params},
                                     sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()).hexdigest()

class Engine:
    """Single worker, 4 queue slots, explicit one-time approvals, redacted audit."""
    terminal = {"COMPLETED", "FAILED", "CANCELLED", "EXPIRED"}
    def __init__(self, telemetry, adapter=None, clock=time.time, profiles=None, journal=None, mesh=None):
        self.telemetry, self.adapter, self.clock = telemetry, adapter or OllamaAdapter(), clock
        self.profiles = validate_profiles(profiles or {}, self.adapter.allowed)
        self.jobs, self.events = {}, deque(maxlen=128)
        self.journal, self.storage_fault = journal, False
        self.mesh=mesh
        self.model_failures, self.model_cooldown_until = 0, 0.0
        self.queue = queue.Queue(maxsize=4)
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.worker = threading.Thread(target=self._work, daemon=True, name="nexus-bounded-worker")
        self.worker.start()

    def _event(self, action, job=None):
        # Do not log prompts, approval credentials, or model response text.
        event={"time":self.clock(),"event":action,"job_id":job["id"] if job else None,
               "operation":job["operation"] if job else None}
        self.events.appendleft(event)
        if self.journal is not None:
            if self.storage_fault: return False
            try: self.journal.append(event,job)
            except Exception:
                self.storage_fault=True
                self.events.appendleft({"time":self.clock(),"event":"journal_fault","job_id":None,"operation":None})
                return False
        return True

    def _require_ready(self):
        if self.storage_fault or self.stop.is_set() or not self.worker.is_alive():
            raise PolicyError("Runtime degraded; no new work accepted. Restart after investigating.",503)

    def health(self):
        with self.lock:
            return {"worker_alive":self.worker.is_alive(),"accepting_work":not self.storage_fault and not self.stop.is_set() and self.worker.is_alive(),
                    "durable":self.journal is not None and not self.storage_fault,
                    "journal_configured":self.journal is not None,"storage_fault":self.storage_fault,
                    "recovered_interrupted":self.journal.recovered if self.journal else 0,
                    "model_consecutive_failures":self.model_failures,
                    "model_cooldown_seconds":max(0,round(self.model_cooldown_until-time.monotonic(),1)),
                    "cpu_worker":"resource-limited-subprocess"}

    def checkpoints(self):
        with self.lock:
            if self.journal is None or self.storage_fault: return []
            try: return self.journal.checkpoints()
            except Exception:
                self.storage_fault=True
                return []

    def _expire(self):
        for job in self.jobs.values():
            if job["state"] == "PROPOSED" and self.clock() >= job["expires_at"]:
                job["state"] = "EXPIRED"
                job["parameters"] = {}
                self._event("approval_expired", job)

    def _public(self, j, show_result=False):
        public = {k:v for k,v in j.items() if k not in ("parameters","cancel","result")}
        if show_result and "result" in j:
            public["result"] = j["result"]
        return copy.deepcopy(public)

    def _validate(self, operation, params):
        if not isinstance(operation, str) or not isinstance(params, dict):
            raise PolicyError("Operation and parameter object required.")
        if operation == "sample_telemetry":
            if params: raise PolicyError("Telemetry operation takes no parameters.")
            return {}
        if operation == "cpu_trial":
            if set(params) != {"milliseconds"} or type(params["milliseconds"]) is not int or not 100 <= params["milliseconds"] <= 1000:
                raise PolicyError("CPU trial requires integer milliseconds from 100 to 1000.")
            return {"milliseconds":params["milliseconds"]}
        if operation=="model_benchmark":
            if set(params)!={"model"} or not isinstance(params["model"],str) or params["model"] not in self.adapter.allowed:
                raise PolicyError("Benchmark requires explicit allowlisted model.",403)
            return {"model":params["model"]}
        if operation=="quadra_demo":
            try: return validate_quadra(params)
            except ValueError as exc: raise PolicyError(str(exc))
        if operation=="quantum_demo":
            if set(params)!={"circuit","shots","seed"} or params["circuit"] not in ("bell","ghz") or type(params["shots"]) is not int or not 1<=params["shots"]<=4096 or type(params["seed"]) is not int or not 0<=params["seed"]<=2**31-1:
                raise PolicyError("Invalid fixed quantum demonstration parameters.")
            return dict(params)
        if operation=="neuromorphic_demo":
            if set(params)!={"steps","drive"} or type(params["steps"]) is not int or not 10<=params["steps"]<=500 or type(params["drive"]) is not int or not 0<=params["drive"]<=100:
                raise PolicyError("Invalid fixed neuron demonstration parameters.")
            return dict(params)
        if operation == "model_chat":
            if set(params) != {"model","prompt"} or not isinstance(params.get("model"),str) or not isinstance(params.get("prompt"),str):
                raise PolicyError("Model chat requires model and prompt strings.")
            if params["model"] not in self.adapter.allowed or not 1 <= len(params["prompt"]) <= 4000:
                raise PolicyError("Model not allowlisted or prompt outside 1..4000 characters.", 403)
            return {"model":params["model"],"prompt":params["prompt"]}
        raise PolicyError("Operation not in capability allowlist.", 403)

    def propose(self, operation, parameters):
        return self._create(operation,self._validate(operation,parameters))

    def plan(self, kind, request):
        """Create a concrete proposal, never execute or silently change it."""
        if not isinstance(request,dict) or not isinstance(kind,str):
            raise PolicyError("Expected plan kind and request object.")
        if kind=="mesh_model" and set(request)=={"strategy","prompt"}:
            if self.mesh is None:raise PolicyError("Mesh disabled.",403)
            with self.lock:self._require_ready()
            try:params=self.mesh.plan_model(request["prompt"],request["strategy"])
            except MeshError as exc:raise PolicyError(str(exc),409)
            return {"job":self._create("mesh_model_chat",params),"parameters":copy.deepcopy(params)}
        if kind=="mesh_cpu" and set(request)=={"milliseconds"}:
            if self.mesh is None:raise PolicyError("Mesh disabled; explicitly enroll nodes.",403)
            with self.lock:self._require_ready()
            try: params=self.mesh.plan(request["milliseconds"])
            except MeshError as exc:raise PolicyError(str(exc),409)
            return {"job":self._create("mesh_cpu_trial",params),"parameters":copy.deepcopy(params)}
        try:
            if kind == "cpu" and set(request)=={"milliseconds"}:
                operation="cpu_trial"
                params,guard=cpu_plan(self.telemetry.sample(),request["milliseconds"])
            elif kind == "model" and set(request)=={"strategy","prompt"}:
                if not isinstance(request["strategy"],str) or not isinstance(request["prompt"],str) or not 1<=len(request["prompt"])<=4000:
                    raise PolicyError("Expected strategy and 1–4000 character prompt.")
                if not self.profiles:
                    raise PolicyError("Adaptive model routing requires configured profiles.",403)
                try: installed=self.adapter.models()
                except Exception: raise PolicyError("Allowlisted model inventory unavailable.",502)
                model,guard=model_plan(self.telemetry.sample(),self.profiles,installed,request["strategy"])
                operation="model_chat"; params={"model":model,"prompt":request["prompt"]}
            else:
                raise PolicyError("Unknown plan kind or invalid request fields.")
        except PlanningError as exc:
            raise PolicyError(str(exc),409)
        params=self._validate(operation,params)
        params["adaptive_guard"]=guard
        job=self._create(operation,params)
        return {"job":job,"parameters":copy.deepcopy(params)}

    def replan(self,job_id):
        """Replace only an unapproved remote proposal; new digest, no silent dispatch."""
        with self.lock:
            self._expire();self._require_ready()
            old=self._get(job_id)
            if old["state"]!="PROPOSED" or old["operation"] not in ("mesh_cpu_trial","mesh_model_chat") or self.mesh is None:
                raise PolicyError("Only an unapproved remote proposal may be replanned.",409)
            params=copy.deepcopy(old["parameters"]);operation=old["operation"];original_digest=old["digest"]
        try:
            if operation=="mesh_cpu_trial":new_params=self.mesh.plan(params["requested_ms"],exclude=params["node"])
            else:new_params=self.mesh.plan_model(params["prompt"],params["strategy"],exclude=params["node"])
        except MeshError as exc:raise PolicyError(str(exc),409)
        with self.lock:
            self._expire();self._require_ready()
            old=self._get(job_id)
            if old["state"]!="PROPOSED" or old["digest"]!=original_digest:
                raise PolicyError("Original proposal changed; no replacement created.",409)
            if new_params["node"]==params["node"]:raise PolicyError("No different eligible node.",409)
            new=self._create(operation,new_params)
            replacement=self._get(new["id"]);replacement["replaces_job_id"]=job_id
            old["state"]="CANCELLED";old["parameters"]={};old["ended_at"]=self.clock();old["replaced_by_job_id"]=new["id"]
            if not self._event("replanned_original_cancelled",old):
                replacement["state"]="CANCELLED";replacement["parameters"]={}
                raise PolicyError("Journal failed during replan; admission blocked.",503)
            return {"job":self._public(replacement),"parameters":copy.deepcopy(new_params)}

    def admission(self):
        with self.lock:
            self._expire()
            return {"queue_depth":self.queue.qsize(),"queue_capacity":4,
                    "running":sum(j["state"] in ("RUNNING","CANCEL_REQUESTED") for j in self.jobs.values()),
                    "pending":sum(j["state"]=="PROPOSED" for j in self.jobs.values()),
                    "profiles":copy.deepcopy(self.profiles),"policy":"adaptive-v1"}

    def _create(self, operation, params):
        with self.lock:
            self._expire()
            self._require_ready()
            if sum(j["state"]=="PROPOSED" for j in self.jobs.values()) >= 16:
                raise PolicyError("Proposal capacity reached.",429)
            # Evict only terminal jobs; never erase work in flight.
            while len(self.jobs) >= 64:
                old = next((key for key,j in self.jobs.items() if j["state"] in self.terminal),None)
                if old is None: raise PolicyError("Job capacity reached.",429)
                del self.jobs[old]
            now = self.clock()
            j = {"id":str(uuid.uuid4()),"operation":operation,"parameters":params,
                 "digest":digest(operation,params),"state":"PROPOSED","created_at":now,"expires_at":now+120,
                 "policy_version":"gen2-beta-4","summary":(
                     "Read system telemetry" if operation=="sample_telemetry" else
                     f"Run CPU trial for {params['milliseconds']} ms (one worker)" if operation=="cpu_trial" else
                     f"Run bounded CPU trial for {params['milliseconds']} ms on enrolled node {params['node']}" if operation=="mesh_cpu_trial" else
                     f"Send {len(params['prompt'])} characters to model {params['model']} on enrolled node {params['node']} (privacy unverified)" if operation=="mesh_model_chat" else
                     f"Run one fixed-prompt performance observation on {params['model']}" if operation=="model_benchmark" else
                     "Run fixed QUADRA research suite (measured CPU; three classical demonstrations)" if operation=="quadra_demo" else
                     f"Classically simulate {params['circuit']} circuit ({params['shots']} shots)" if operation=="quantum_demo" else
                     f"Classically simulate leaky integrate-and-fire neuron ({params['steps']} steps)" if operation=="neuromorphic_demo" else
                     f"Send {len(params['prompt'])} characters to configured Ollama model {params['model']} (backend may be remote)"),
                 "cancel":threading.Event()}
            if "adaptive_guard" in params: j["adaptive_plan"]=copy.deepcopy(params["adaptive_guard"])
            if operation in ("mesh_cpu_trial","mesh_model_chat"):j["mesh_plan"]=copy.deepcopy({k:v for k,v in params.items() if k!="prompt"})
            self.jobs[j["id"]] = j
            if not self._event("proposed",j):
                del self.jobs[j["id"]]
                raise PolicyError("Journal write failed; proposal rejected.",503)
            return self._public(j)

    def _get(self, job_id):
        if not isinstance(job_id,str) or job_id not in self.jobs:
            raise PolicyError("Unknown job.",404)
        return self.jobs[job_id]

    def approve(self, job_id, supplied_digest):
        with self.lock:
            self._expire()
            self._require_ready()
            j = self._get(job_id)
            if j["state"] != "PROPOSED":
                raise PolicyError("Job is not awaiting approval.",409)
            if not isinstance(supplied_digest,str) or supplied_digest != j["digest"]:
                raise PolicyError("Digest mismatch: proposal not authorized.",403)
            if digest(j["operation"], j["parameters"]) != j["digest"]:
                raise PolicyError("Stored operation changed.",403)
            if self.queue.full():
                raise PolicyError("Job queue full; retry before approval expires.",429)
            j["state"] = "QUEUED"; j["approved_at"] = self.clock()
            if not self._event("approved",j):
                j["state"]="FAILED";j["parameters"]={};j["error"]="Journal failure before queueing."
                raise PolicyError("Journal write failed; approval rejected.",503)
            self.queue.put_nowait(job_id)
            return self._public(j)

    def cancel(self, job_id):
        with self.lock:
            self._expire()
            j = self._get(job_id)
            if j["state"] in self.terminal:
                raise PolicyError("Job already terminal.",409)
            j["cancel"].set()
            if j["state"] in ("PROPOSED","QUEUED"):
                j["state"] = "CANCELLED"
                j["parameters"] = {}
                j["ended_at"] = self.clock()
            else:
                j["state"] = "CANCEL_REQUESTED"
            self._event("cancellation_requested",j)
            return self._public(j)

    def list_jobs(self):
        with self.lock:
            self._expire()
            return [self._public(j) for j in reversed(list(self.jobs.values()))]

    def get_job(self, job_id):
        with self.lock:
            self._expire()
            return self._public(self._get(job_id),True)

    def audit(self):
        with self.lock:
            if self.journal is not None and not self.storage_fault:
                try: return self.journal.events()
                except Exception: self.storage_fault=True
            return list(self.events)

    def _work(self):
        while not self.stop.is_set():
            try: job_id = self.queue.get(timeout=.1)
            except queue.Empty: continue
            try:
                with self.lock:
                    j = self.jobs.get(job_id)
                    if not j or j["state"] != "QUEUED": continue
                    j["state"] = "RUNNING"; j["started_at"] = self.clock()
                    params = dict(j["parameters"])
                    if self.storage_fault or not self._event("running",j):
                        j["state"]="FAILED";j["parameters"]={};j["error"]="Journal unavailable; execution not started."
                        j["ended_at"]=self.clock()
                        continue
                try:
                    op = j["operation"]
                    if "adaptive_guard" in params:
                        recheck(self.telemetry.sample(),params["adaptive_guard"])
                    if j["cancel"].is_set():
                        raise PlanningError("Operation cancelled before execution.")
                    if op == "sample_telemetry": result = self.telemetry.sample()
                    elif op == "cpu_trial":
                        result=cpu_trial(params["milliseconds"],j["cancel"])
                    elif op=="mesh_cpu_trial": result=self.mesh.run(params,j["id"])
                    elif op=="mesh_model_chat": result=self.mesh.run_model(params,j["id"])
                    elif op=="quadra_demo": result=run_quadra(params,j["cancel"])
                    elif op=="quantum_demo": result=quantum(**params)
                    elif op=="neuromorphic_demo": result=neuromorphic(**params)
                    else:
                        with self.lock:
                            if time.monotonic()<self.model_cooldown_until:
                                raise WorkerError("Model circuit open.")
                        try:
                            result=self.adapter.benchmark(params["model"]) if op=="model_benchmark" else self.adapter.chat(params["model"],params["prompt"])
                        except Exception:
                            with self.lock:
                                self.model_failures+=1
                                if self.model_failures>=3:
                                    self.model_cooldown_until=time.monotonic()+30
                            raise
                        else:
                            with self.lock:
                                self.model_failures=0;self.model_cooldown_until=0.0
                    with self.lock:
                        if j["cancel"].is_set():
                            j["state"]="CANCELLED"
                        else:
                            j["state"]="COMPLETED"; j["result"]=result
                except MeshError:
                    with self.lock:
                        j["state"]="CANCELLED" if j["cancel"].is_set() else "FAILED"
                        if j["state"]=="FAILED":j["error"]="Remote node rejected the task or connection failed; execution outcome may be unknown. No retry."
                except WorkerError:
                    with self.lock:
                        j["state"]="CANCELLED" if j["cancel"].is_set() else "FAILED"
                        if j["state"]=="FAILED": j["error"]="Worker failed or model circuit open; no automatic retry."
                except PlanningError:
                    with self.lock:
                        j["state"]="CANCELLED" if j["cancel"].is_set() else "FAILED"
                        if j["state"]=="FAILED": j["error"]="Adaptive preflight rejected changed conditions; create a new proposal."
                except Exception:
                    # Deliberately redact raw exception and potentially sensitive upstream text.
                    with self.lock:
                        j["state"]="CANCELLED" if j["cancel"].is_set() else "FAILED"
                        if j["state"]=="FAILED": j["error"]="Operation failed or backend unavailable."
                finally:
                    with self.lock:
                        j["parameters"]={}; j["ended_at"]=self.clock(); self._event(j["state"].lower(),j)
            finally:
                self.queue.task_done()

    def close(self):
        self.stop.set()
        with self.lock:
            for j in self.jobs.values():
                if j["state"] not in self.terminal:
                    j["cancel"].set()
                    if j["state"] in ("PROPOSED","QUEUED"):
                        j["state"]="CANCELLED";j["parameters"]={};j["ended_at"]=self.clock()
                        self._event("cancelled_on_shutdown",j)
        self.worker.join(timeout=1)
        with self.lock:
            if self.journal is not None:
                self.journal.close()

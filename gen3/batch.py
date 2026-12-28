"""Beta 1: durable, opt-in batches of fixed CPU and exact-model requests on the trusted GEN II mesh."""
import argparse
import concurrent.futures
import copy
import hashlib
import hmac
import json
from pathlib import Path
import sys
import threading
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gen2"))
from mesh import MeshError, PROTOCOL, load_mesh
from planner import cpu_limit, memory_budget, PlanningError
from hypercore import identifier, integer
from batch_journal import BatchJournal, JournalError
from heterogeneous import STRATEGIES, model_candidate, model_preflight

PROPOSAL_TTL = 30
MIN_HEADROOM_MIB = 256

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def jobs_checked(jobs):
    if not isinstance(jobs,list) or not 1 <= len(jobs) <= 16:
        raise ValueError("Supply 1–16 typed workload descriptors.")
    result=[]
    for j in jobs:
        if not isinstance(j,dict):raise ValueError("Expected a job object.")
        kind=j.get("kind","cpu_trial")
        if kind=="cpu_trial":
            if set(j) not in ({"id","milliseconds","priority"},{"id","kind","milliseconds","priority"}):
                raise ValueError("Expected exact CPU trial fields.")
            integer(j["milliseconds"],100,1000)
        elif kind=="model_chat":
            if set(j)!={"id","kind","model","prompt","priority","strategy"}:
                raise ValueError("Expected exact model request fields.")
            if (not isinstance(j["model"],str) or not 1<=len(j["model"])<=128 or
                not isinstance(j["prompt"],str) or not 1<=len(j["prompt"])<=4000 or
                j["strategy"] not in STRATEGIES):
                raise ValueError("Invalid exact model request.")
        else:raise ValueError("Unsupported workload kind.")
        identifier(j["id"])
        integer(j["priority"],1,5)
        result.append(dict(j,kind=kind))
    if len({j["id"] for j in result})!=len(result):
        raise ValueError("Duplicate job IDs.")
    return sorted(result,key=lambda j:(-j["priority"],j["id"]))

def eligible(n,milliseconds,now):
    try:
        age=now-n["observed_at"]
        if not n["online"] or n["busy"] or not 0 <= age <= PROPOSAL_TTL:
            return False
        budget,_=memory_budget({"memory":{"total_bytes":n["total_memory_bytes"],
                                          "available_bytes":n["available_memory_bytes"]}})
        return budget>=MIN_HEADROOM_MIB and cpu_limit(n)>=milliseconds
    except (KeyError,TypeError,PlanningError):
        return False

class Batch:
    """Single-use approval; optional private journal, no automatic retry or reassignment."""
    def __init__(self,mesh,wall=time.time,clock=time.monotonic,journal=None):
        self.mesh=mesh;self.wall=wall;self.clock=clock
        self.lock=threading.Lock()
        self._plan=None;self._digest=None;self._deadline=None
        self._spent=False;self._states={};self.journal=journal;self.storage_fault=False;self._jobs=None

    def propose(self,jobs):
        jobs=jobs_checked(jobs)
        with self.lock:
            if self._plan is not None or self.storage_fault:raise ValueError("Batch already proposed or storage faulted.")
            snapshots=self.mesh.discover()
            now=self.wall()
            chosen=[];deferred=[];used=set()
            for j in jobs:
                options=[]
                for n in snapshots:
                    if n["id"] in used or n["id"] not in self.mesh.nodes:continue
                    entry=self.mesh.nodes[n["id"]]
                    if j["kind"]=="cpu_trial":
                        if not eligible(n,j["milliseconds"],now):continue
                        params={"milliseconds":j["milliseconds"]}
                        score=(n["cpu_percent"],n["id"])
                    else:
                        profile=model_candidate(n,entry,j,now)
                        if not profile:continue
                        score=profile.pop("score")
                        params={**profile,"model":j["model"],"prompt":j["prompt"],"strategy":j["strategy"]}
                    options.append((score,n,params))
                if not options:
                    deferred.append({"job":j["id"],"reason":"no_eligible_idle_node"})
                    continue
                _,n,params=min(options,key=lambda v:v[0])
                used.add(n["id"])
                chosen.append({"job":j["id"],"kind":j["kind"],"node":n["id"],**params,
                               "node_fingerprint":self.mesh.nodes[n["id"]]["fingerprint"],"protocol":PROTOCOL,
                               "remote_task_id":str(uuid.uuid4()),"observed_cpu_percent":n["cpu_percent"]})
            self._plan={"schema":"quenne-hypercore-mixed-batch-v1","version":"0.3.0-beta.1","batch_id":str(uuid.uuid4()),
                        "created_at":now,"expires_at":now+PROPOSAL_TTL,"placements":chosen,"deferred":deferred,
                        "execution_authorized":False,"no_retry":True}
            self._jobs=copy.deepcopy(jobs)
            self._deadline=self.clock()+PROPOSAL_TTL
            if self.journal:
                try:self.journal.create(self._plan)
                except JournalError:self.storage_fault=True;raise
            self._digest=digest(self._plan)
            self._states={j["job"]:"PROPOSED" for j in chosen}
            return {**copy.deepcopy(self._plan),"approval_digest":self._digest}

    def cancel(self,job_id):
        """Cancel only before the child is marked dispatched; never claim remote cancellation."""
        with self.lock:
            if self._states.get(job_id) not in ("PROPOSED","APPROVED") or self.storage_fault:
                return False
            if not self._transition(job_id,"CANCELLED_BEFORE_DISPATCH"):return False
            return True

    def _transition(self,job,state):
        if self.storage_fault:return False
        if self.journal:
            try:self.journal.transition(self._plan["batch_id"],job,self._states[job],state)
            except JournalError:self.storage_fault=True;return False
        self._states[job]=state
        return True

    def status(self):
        with self.lock:
            return {"batch_id":self._plan["batch_id"] if self._plan else None,
                    "states":dict(self._states),"approval_spent":self._spent,
                    "storage_fault":self.storage_fault,"automatic_replay":False}

    def replan(self):
        """Explicitly invalidate an unused batch, then propose a new one with fresh telemetry."""
        with self.lock:
            if self._plan is None or self._spent or self.storage_fault:
                raise ValueError("No unused healthy proposal to replace.")
            jobs=[copy.deepcopy(j) for j in self._jobs if self._states.get(j["id"])!="CANCELLED_BEFORE_DISPATCH"]
            if not jobs:raise ValueError("No uncancelled jobs to replan.")
            if self.journal:
                try:self.journal.supersede(self._plan["batch_id"])
                except JournalError:self.storage_fault=True;raise
            self._spent=True
            for job,state in list(self._states.items()):
                if state=="PROPOSED":self._states[job]="SUPERSEDED_BEFORE_DISPATCH"
        replacement=Batch(self.mesh,self.wall,self.clock,self.journal)
        return replacement,replacement.propose(jobs)

    def execute(self,approval_digest):
        with self.lock:
            if self._plan is None or self._spent or self.storage_fault:raise ValueError("No unused healthy batch proposal.")
            if not isinstance(approval_digest,str) or not approval_digest.isascii() or not hmac.compare_digest(approval_digest,self._digest):
                raise ValueError("Approval digest mismatch.")
            if self.clock()>=self._deadline:raise ValueError("Batch approval expired.")
            if self.journal:
                try:self.journal.approve(self._plan["batch_id"])
                except JournalError:self.storage_fault=True;raise
            self._spent=True
            for job,state in list(self._states.items()):
                if state=="PROPOSED":self._states[job]="APPROVED"
            plan=copy.deepcopy(self._plan)
        started=self.clock()
        try:
            snapshots={n["id"]:n for n in self.mesh.discover()}
        except MeshError:
            snapshots={}
        def child(p):
            job=p["job"];node=p["node"]
            with self.lock:
                if self._states[job]=="CANCELLED_BEFORE_DISPATCH":
                    return {"job":job,"node":node,"state":"CANCELLED_BEFORE_DISPATCH"}
                if self.storage_fault:return {"job":job,"node":node,"state":"STORAGE_FAULT_BEFORE_DISPATCH"}
                enrolled=self.mesh.nodes.get(node)
                current=snapshots.get(node,{})
                valid=(eligible(current,p["milliseconds"],self.wall()) if p["kind"]=="cpu_trial"
                       else model_preflight(current,enrolled or {},p,self.wall()))
                if self.clock()>=self._deadline or not enrolled or enrolled["fingerprint"]!=p["node_fingerprint"] or not valid:
                    if not self._transition(job,"REJECTED_BEFORE_DISPATCH"):
                        return {"job":job,"node":node,"state":"STORAGE_FAULT_BEFORE_DISPATCH"}
                    return {"job":job,"node":node,"state":"REJECTED_BEFORE_DISPATCH"}
                # Durable write-ahead intent is mandatory before any network dispatch.
                if not self._transition(job,"DISPATCH_INTENT"):
                    return {"job":job,"node":node,"state":"STORAGE_FAULT_BEFORE_DISPATCH"}
            tick=self.clock()
            try:
                result=(self.mesh.run(p,p["remote_task_id"]) if p["kind"]=="cpu_trial"
                        else self.mesh.run_model(p,p["remote_task_id"]))
                state="COMPLETED"
            except Exception:
                # Rejections and lost responses cannot safely be distinguished here.
                result=None;state="OUTCOME_UNKNOWN_NO_RETRY"
            with self.lock:
                if not self._transition(job,state):
                    # The remote action may have finished; durable intent remains unresolved.
                    state="OUTCOME_UNKNOWN_STORAGE_FAULT";result=None
            return {"job":job,"node":node,"state":state,"coordinator_seconds":round(self.clock()-tick,6),
                    "result":result}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(child,plan["placements"]))
        return {"batch_id":plan["batch_id"],"approved_digest":self._digest,
                "results":results,"deferred":plan["deferred"],"wall_seconds":round(self.clock()-started,6),
                "remote_execution_independently_attested":False,"speedup_verified":False,
                "storage_fault":self.storage_fault}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mesh-config",help="Existing private GEN II enrollment config.")
    p.add_argument("--jobs",help="Local JSON array of CPU or exact-model descriptors.")
    p.add_argument("--state-dir",default=str(Path.home()/".local/state/quenne-nexus/gen3"),help="Private durable batch state.")
    p.add_argument("--status",action="store_true",help="Inspect saved checkpoints without contacting nodes.")
    args=p.parse_args(argv)
    if args.status and (args.mesh_config or args.jobs):p.error("--status is standalone.")
    if not args.status and not (args.mesh_config and args.jobs):p.error("--mesh-config and --jobs required.")
    try:
        with BatchJournal(args.state_dir) as journal:
            if args.status:
                print(json.dumps(journal.status(),indent=2));return 0
            return run_cli(args,journal)
    except (ValueError,OSError,MeshError,JournalError,EOFError) as e:
        p.error(str(e))

def run_cli(args,journal):
    try:
        with open(args.jobs,"rb") as f:raw=f.read(65537)
        if len(raw)>65536:raise ValueError("Jobs file too large.")
        jobs=jobs_checked(json.loads(raw))
        mesh=load_mesh(args.mesh_config)
        # A read-only warm-up sample permits Linux CPU delta telemetry; no work starts.
        mesh.discover()
        time.sleep(0.25)
        batch=Batch(mesh,journal=journal)
        proposal=batch.propose(jobs)
        print(json.dumps(proposal,indent=2),flush=True)
        if not proposal["placements"]:
            print("No eligible placements; nothing dispatched.",file=sys.stderr)
            return 1
        supplied=input("Type full approval digest to dispatch, or REPLAN for a fresh proposal: ").strip()
        while supplied=="REPLAN":
            batch,proposal=batch.replan()
            print(json.dumps(proposal,indent=2),flush=True)
            if not proposal["placements"]:return 1
            supplied=input("Type full new approval digest to dispatch, or REPLAN: ").strip()
        result=batch.execute(supplied)
        print(json.dumps(result,indent=2),flush=True)
        return 0 if all(r["state"]=="COMPLETED" for r in result["results"]) and not result["deferred"] else 1
    except (ValueError,OSError,MeshError,JournalError,EOFError):
        raise
if __name__=="__main__":sys.exit(main())

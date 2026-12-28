"""Alpha 2: opt-in, one-shot batch of fixed CPU trials on the trusted GEN II mesh."""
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

PROPOSAL_TTL = 30
MIN_HEADROOM_MIB = 256

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def jobs_checked(jobs):
    if not isinstance(jobs,list) or not 1 <= len(jobs) <= 16:
        raise ValueError("Supply 1–16 fixed CPU trial descriptors.")
    result=[]
    for j in jobs:
        if not isinstance(j,dict) or set(j)!={"id","milliseconds","priority"}:
            raise ValueError("Expected exact id, milliseconds, priority fields.")
        identifier(j["id"])
        integer(j["milliseconds"],100,1000)
        integer(j["priority"],1,5)
        result.append(dict(j))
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
    """Single-use, memory-only approval object; no automatic retry or reassignment."""
    def __init__(self,mesh,wall=time.time,clock=time.monotonic):
        self.mesh=mesh;self.wall=wall;self.clock=clock
        self.lock=threading.Lock()
        self._plan=None;self._digest=None;self._deadline=None
        self._spent=False;self._states={}

    def propose(self,jobs):
        jobs=jobs_checked(jobs)
        with self.lock:
            if self._plan is not None:raise ValueError("Batch already proposed.")
            snapshots=self.mesh.discover()
            now=self.wall()
            chosen=[];deferred=[];used=set()
            for j in jobs:
                candidates=[n for n in snapshots if n["id"] not in used and n["id"] in self.mesh.nodes
                            and eligible(n,j["milliseconds"],now)]
                if not candidates:
                    deferred.append({"job":j["id"],"reason":"no_eligible_idle_node"})
                    continue
                n=min(candidates,key=lambda n:(n["cpu_percent"],n["id"]))
                used.add(n["id"])
                chosen.append({"job":j["id"],"node":n["id"],"milliseconds":j["milliseconds"],
                               "node_fingerprint":self.mesh.nodes[n["id"]]["fingerprint"],"protocol":PROTOCOL,
                               "remote_task_id":str(uuid.uuid4()),"observed_cpu_percent":n["cpu_percent"]})
            self._plan={"schema":"quenne-hypercore-cpu-batch-v1","version":"0.3.0-alpha.2","batch_id":str(uuid.uuid4()),
                        "created_at":now,"expires_at":now+PROPOSAL_TTL,"placements":chosen,"deferred":deferred,
                        "execution_authorized":False,"no_retry":True}
            self._digest=digest(self._plan);self._deadline=self.clock()+PROPOSAL_TTL
            self._states={j["job"]:"PROPOSED" for j in chosen}
            return {**copy.deepcopy(self._plan),"approval_digest":self._digest}

    def cancel(self,job_id):
        """Cancel only before the child is marked dispatched; never claim remote cancellation."""
        with self.lock:
            if self._states.get(job_id)!="PROPOSED":
                return False
            self._states[job_id]="CANCELLED_BEFORE_DISPATCH"
            return True

    def execute(self,approval_digest):
        with self.lock:
            if self._plan is None or self._spent:raise ValueError("No unused batch proposal.")
            if not isinstance(approval_digest,str) or not approval_digest.isascii() or not hmac.compare_digest(approval_digest,self._digest):
                raise ValueError("Approval digest mismatch.")
            if self.clock()>=self._deadline:raise ValueError("Batch approval expired.")
            self._spent=True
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
                enrolled=self.mesh.nodes.get(node)
                if self.clock()>=self._deadline or not enrolled or enrolled["fingerprint"]!=p["node_fingerprint"] or not eligible(snapshots.get(node,{}),p["milliseconds"],self.wall()):
                    self._states[job]="REJECTED_BEFORE_DISPATCH"
                    return {"job":job,"node":node,"state":"REJECTED_BEFORE_DISPATCH"}
                self._states[job]="DISPATCHED"
            tick=self.clock()
            try:
                result=self.mesh.run(p,p["remote_task_id"])
                state="COMPLETED"
            except Exception:
                # Rejections and lost responses cannot safely be distinguished here.
                result=None;state="OUTCOME_UNKNOWN_NO_RETRY"
            with self.lock:self._states[job]=state
            return {"job":job,"node":node,"state":state,"coordinator_seconds":round(self.clock()-tick,6),
                    "result":result}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(child,plan["placements"]))
        return {"batch_id":plan["batch_id"],"approved_digest":self._digest,
                "results":results,"deferred":plan["deferred"],"wall_seconds":round(self.clock()-started,6),
                "remote_execution_independently_attested":False,"speedup_verified":False}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mesh-config",required=True,help="Existing private GEN II enrollment config.")
    p.add_argument("--jobs",required=True,help="Local JSON array of fixed CPU trial descriptors.")
    args=p.parse_args(argv)
    try:
        with open(args.jobs,"rb") as f:raw=f.read(65537)
        if len(raw)>65536:raise ValueError("Jobs file too large.")
        jobs=jobs_checked(json.loads(raw))
        mesh=load_mesh(args.mesh_config)
        # A read-only warm-up sample permits Linux CPU delta telemetry; no work starts.
        mesh.discover()
        time.sleep(0.25)
        batch=Batch(mesh)
        proposal=batch.propose(jobs)
        print(json.dumps(proposal,indent=2),flush=True)
        if not proposal["placements"]:
            print("No eligible placements; nothing dispatched.",file=sys.stderr)
            return 1
        supplied=input("Review exact destinations and durations. Type the full approval digest to dispatch: ").strip()
        result=batch.execute(supplied)
        print(json.dumps(result,indent=2),flush=True)
        return 0 if all(r["state"]=="COMPLETED" for r in result["results"]) and not result["deferred"] else 1
    except (ValueError,OSError,MeshError,EOFError) as e:
        p.error(str(e))
if __name__=="__main__":sys.exit(main())

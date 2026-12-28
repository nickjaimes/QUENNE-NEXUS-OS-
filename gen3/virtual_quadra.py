"""GEN III Beta 2: one opt-in local controller for four bounded computational engines."""
import argparse
import copy
import hashlib
import hmac
import json
import sys
import threading
import time
import uuid
from hypercore import identifier,integer
from virtual_engines import OPERATIONS,validate,execute_kernel

VERSION="0.3.0-beta.2"
TTL=60
EXECUTION_MODES={"binary":"native_cpu","quantum":"cpu_simulation",
                 "photonic":"cpu_simulation","neuromorphic":"cpu_simulation"}

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def capabilities():
    return {"version":VERSION,"backend":"python_cpu_stdlib",
            "engines":[{"engine":e,"operations":[o for o,layer in OPERATIONS.items() if layer==e],
                        "execution_mode":mode,"physical_specialized_hardware_verified":False}
                       for e,mode in EXECUTION_MODES.items()],
            "distributed_execution":False,"automatic_hardware_fallback":False}

def checked_jobs(jobs):
    if not isinstance(jobs,list) or not 1<=len(jobs)<=16:raise ValueError("Supply 1–16 jobs.")
    result=[]
    for j in jobs:
        if not isinstance(j,dict) or set(j)!={"id","operation","priority","parameters"}:
            raise ValueError("Expected exact workload fields.")
        ident=identifier(j["id"]);op=j["operation"]
        if not isinstance(op,str) or op not in OPERATIONS:raise ValueError("Unsupported operation.")
        result.append({"id":ident,"operation":op,"priority":integer(j["priority"],1,5),
                       "parameters":validate(op,j["parameters"])})
    if len(set(j["id"] for j in result))!=len(result):raise ValueError("Duplicate workload ID.")
    return sorted(result,key=lambda j:(-j["priority"],j["id"]))

class ControlPlane:
    """Single-use, local, bounded execution. No network, persistent queue or replay."""
    def __init__(self,clock=time.monotonic,wall=time.time):
        self._clock=clock;self._wall=wall;self._lock=threading.Lock()
        self._plan=None;self._digest=None;self._deadline=None
        self._spent=False;self._states={}

    def propose(self,jobs):
        jobs=checked_jobs(jobs)
        with self._lock:
            if self._plan is not None:raise ValueError("One proposal per controller.")
            start=self._wall()
            self._plan={"schema":"quenne-virtual-quadra-v1","version":VERSION,
                        "proposal_id":str(uuid.uuid4()),"created_at":start,"expires_at":start+TTL,
                        "jobs":[dict(j,engine=OPERATIONS[j["operation"]],
                                     backend=EXECUTION_MODES[OPERATIONS[j["operation"]]]) for j in jobs],
                        "execution_authorized":False,"automatic_retry":False,"physical_acceleration":False}
            self._deadline=self._clock()+TTL;self._digest=digest(self._plan)
            self._states={j["id"]:"PROPOSED" for j in jobs}
            return dict(copy.deepcopy(self._plan),approval_digest=self._digest)

    def status(self):
        with self._lock:
            return {"proposal_id":self._plan["proposal_id"] if self._plan else None,
                    "states":dict(self._states),"approval_spent":self._spent,
                    "persistent":False,"automatic_replay":False}

    def cancel(self,job_id):
        with self._lock:
            if self._states.get(job_id) not in ("PROPOSED","APPROVED"):return False
            self._states[job_id]="CANCELLED_BEFORE_EXECUTION"
            return True

    def execute(self,approval_digest):
        with self._lock:
            if self._plan is None or self._spent:raise ValueError("No unused proposal.")
            if not isinstance(approval_digest,str) or not approval_digest.isascii() or not hmac.compare_digest(approval_digest,self._digest):
                raise ValueError("Approval digest mismatch.")
            if self._clock()>=self._deadline:raise ValueError("Approval expired.")
            self._spent=True
            jobs=copy.deepcopy(self._plan["jobs"])
            for ident,state in self._states.items():
                if state=="PROPOSED":self._states[ident]="APPROVED"
        results=[];start=self._clock();failed=False
        for j in jobs:
            ident=j["id"]
            with self._lock:
                if self._states[ident]=="CANCELLED_BEFORE_EXECUTION":
                    results.append({"id":ident,"engine":j["engine"],"state":self._states[ident]});continue
                if failed or self._clock()>=self._deadline:
                    self._states[ident]="SKIPPED_AFTER_FAILURE" if failed else "EXPIRED_BEFORE_EXECUTION"
                    results.append({"id":ident,"engine":j["engine"],"state":self._states[ident]});continue
                self._states[ident]="RUNNING"
            tick=self._clock()
            try:
                payload=execute_kernel(j["operation"],j["parameters"])
                state="COMPLETED"
            except Exception:
                payload=None;state="FAILED";failed=True
            elapsed=round(self._clock()-tick,9)
            with self._lock:self._states[ident]=state
            results.append({"id":ident,"engine":j["engine"],"operation":j["operation"],
                            "backend":j["backend"],"state":state,"elapsed_seconds":elapsed,"result":payload})
        return {"version":VERSION,"proposal_id":self._plan["proposal_id"],"approval_digest":self._digest,
                "results":results,"wall_seconds":round(self._clock()-start,9),
                "summary":{engine:sum(r["engine"]==engine and r["state"]=="COMPLETED" for r in results)
                           for engine in EXECUTION_MODES},
                "physical_acceleration_verified":False,"speedup_verified":False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capabilities",action="store_true")
    mode.add_argument("--jobs",help="Local JSON array of typed jobs, at most 64 KiB.")
    args=parser.parse_args(argv)
    if args.capabilities:
        print(json.dumps(capabilities(),indent=2));return 0
    try:
        with open(args.jobs,"rb") as f:data=f.read(65537)
        if len(data)>65536:raise ValueError("Jobs file too large.")
        controller=ControlPlane()
        proposal=controller.propose(json.loads(data))
        print(json.dumps(proposal,indent=2),flush=True)
        approved=input("Type the full approval digest to execute this local plan: ").strip()
        outcome=controller.execute(approved)
        print(json.dumps(outcome,indent=2),flush=True)
        return 0 if all(r["state"]=="COMPLETED" for r in outcome["results"]) else 1
    except (ValueError,OSError,EOFError) as error:
        parser.error(str(error))

if __name__=="__main__":sys.exit(main())

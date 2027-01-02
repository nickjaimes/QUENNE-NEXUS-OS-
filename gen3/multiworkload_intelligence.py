"""Multi-workload calibration, correctness-gated timing learning and frozen routing."""
import argparse
import copy
import hashlib
import json
import math
import platform
import random
import statistics
import time
from fractions import Fraction
from decimal import Decimal
from pathlib import Path
from virtual_engines import execute_kernel
VERSION="1.0.0"
TASKS=("smoothing","optical_difference","probability","sustained_event")
NAMES={"smoothing":"Paired signal smoothing","optical_difference":"Ideal optical differential intensity",
       "probability":"Analytic scenario probability","sustained_event":"Constant-drive spike count"}
ENGINES={"smoothing":"binary","optical_difference":"photonic","probability":"quantum","sustained_event":"neuromorphic"}
METHODS=("general_engine","specialized_cpu")
SIZES=(4,16)
ROUNDS=9
ALPHA=.35
WARMUP=3
REPEATS=21
CAL_SEED=20270103
EVAL_SEED=20270113

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def source_hashes():
    root=Path(__file__).resolve().parent
    return {name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in
            ("multiworkload_intelligence.py","virtual_engines.py","hypercore.py")}

def fixture(task,n,seed):
    rng=random.Random(seed)
    if task in ("smoothing","optical_difference"):return [[rng.randint(0,1000),rng.randint(0,1000)] for _ in range(n)]
    if task=="probability":return [rng.randint(0,180) for _ in range(n)]
    if task=="sustained_event":return [rng.randint(0,100) for _ in range(n)]
    raise ValueError("Unknown workload")

def validate(task,values):
    if task not in TASKS or not isinstance(values,list) or len(values) not in SIZES:
        raise ValueError("Known workload and exactly 4 or 16 cases required")
    def valid(x,upper):return type(x) is int and 0<=x<=upper
    if task in ("smoothing","optical_difference"):
        if any(not isinstance(p,list) or len(p)!=2 or any(not valid(x,1000) for x in p) for p in values):raise ValueError("Expected bounded integer pairs 0–1000")
    elif any(not valid(x,180 if task=="probability" else 100) for x in values):raise ValueError("Input outside workload bounds")
    return values

def oracle(task,values):
    # Independent specification-level implementation, not included in timed execution.
    if task=="smoothing":
        return [[float(Fraction(3*a+b,4)),float(Fraction(a+3*b,4))] for a,b in values]
    if task=="optical_difference":
        return [float(Fraction((a-b)**2,2000000)) for a,b in values]
    if task=="probability":
        return [(1-math.cos(math.radians(a)))/2 for a in values]
    if task=="sustained_event":
        result=[]
        for d in values:
            v=Decimal(0); count=0
            for _ in range(100):
                v=Decimal(".85")*v+Decimal(d)/100
                if v>=1:v=Decimal(0);count+=1
            result.append(count)
        return result
    raise ValueError("Unknown workload")

def execute(task,method,values):
    values=validate(task,values)
    if method not in METHODS:raise ValueError("Unknown implementation")
    if method=="specialized_cpu":
        if task=="smoothing":return [[(3*a+b)/4,(a+3*b)/4] for a,b in values]
        if task=="optical_difference":return [(a-b)**2/2000000 for a,b in values]
        if task=="probability":return [math.sin(math.radians(a)/2)**2 for a in values]
        if task=="sustained_event":
            # Constant drive, fixed leak, reset to zero: find first threshold crossing.
            out=[]
            for d in values:
                k=next((t for t in range(1,101) if (d/100)*(1-.85**t)/.15>=1-1e-12),None)
                out.append(100//k if k else 0)
            return out
    if task=="smoothing":
        b=execute_kernel("binary.matmul",{"left":[[3,1],[1,3]],"right":[[p[0] for p in values],[p[1] for p in values]]})["matrix"]
        return [[a/4,c/4] for a,c in zip(*b)]
    if task=="optical_difference":
        return [execute_kernel("photonic.interferometer",{"inputs":[[a,0],[b,0]],
            "stages":[{"a":0,"b":1,"mix_deg":45,"phase_deg":0}]})["intensities"][1] for a,b in values]
    if task=="probability":
        # Only theoretical probability is the requested output; one seeded sample is unused.
        return [execute_kernel("quantum.entangle",{"qubits":3,"angle_deg":a,"shots":1,"seed":0})["probabilities"]["111"] for a in values]
    if task=="sustained_event":
        # Independent neurons, batch at most eight per kernel call.
        out=[]
        for i in range(0,len(values),8):
            d=values[i:i+8]
            out+=execute_kernel("neuromorphic.spiking_network",{"drives":d,"weights":[[0]*len(d) for _ in d],"steps":100})["spike_counts"]
        return out

def max_error(a,b):
    if isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        return max((max_error(x,y) for x,y in zip(a,b)),default=0.)
    if type(a) in (float,int) and type(b) in (float,int) and math.isfinite(a) and math.isfinite(b):return abs(a-b)
    return math.inf

def acceptable(task,error):
    return math.isfinite(error) and error <= (0 if task in ("smoothing","sustained_event") else 1e-10)

class Learner:
    """In-memory EWMA; a single failed correctness observation excludes a candidate."""
    def __init__(self):self.states={}
    def observe(self,key,method,elapsed,error,task):
        if method not in METHODS or not math.isfinite(elapsed) or elapsed<=0:raise ValueError("Invalid observation")
        state=self.states.setdefault(key,{}).setdefault(method,{"samples_ms":[],"ewma_ms":None,"quality_pass":True,"max_error":0.})
        state["samples_ms"].append(elapsed)
        state["ewma_ms"]=elapsed if state["ewma_ms"] is None else ALPHA*elapsed+(1-ALPHA)*state["ewma_ms"]
        state["quality_pass"]=state["quality_pass"] and acceptable(task,error)
        state["max_error"]=max(state["max_error"],error) if state["max_error"] is not None and math.isfinite(error) else None
    def choose(self,key):
        s=self.states.get(key,{})
        eligible=[m for m,x in s.items() if x["quality_pass"] and len(x["samples_ms"])>=ROUNDS]
        if not eligible:raise ValueError("No correctness-qualified calibrated method")
        return min(eligible,key=lambda m:(s[m]["ewma_ms"],m))

def timed(fn):
    for _ in range(WARMUP):fn()
    samples=[]
    for _ in range(REPEATS):
        t=time.perf_counter_ns();fn();samples.append((time.perf_counter_ns()-t)/1e6)
    return {"median_ms":statistics.median(samples),"p95_ms":sorted(samples)[math.ceil(.95*len(samples))-1],"samples_ms":samples}

def calibrate():
    learner=Learner();cal_ids=[]
    for j,task in enumerate(TASKS):
        for n in SIZES:
            key=f"{task}:{n}"
            for k in range(ROUNDS):
                values=fixture(task,n,CAL_SEED+j*1000+n*20+k)
                cal_ids.append(digest([task,values]));expected=oracle(task,values)
                order=METHODS if k%2==0 else METHODS[::-1]
                for method in order:
                    execute(task,method,values) # warm one candidate on current batch
                    tick=time.perf_counter_ns();actual=execute(task,method,values);ms=(time.perf_counter_ns()-tick)/1e6
                    learner.observe(key,method,ms,max_error(actual,expected),task)
    choices={key:learner.choose(key) for key in learner.states}
    payload={"schema":"quenne-multiworkload-profile-v1","source_sha256":source_hashes(),
             "calibration":{"rounds":ROUNDS,"alpha":ALPHA,"seed":CAL_SEED,"fixture_hashes":cal_ids},
             "choices":choices,"states":learner.states,"environment":{"system":platform.system(),"architecture":platform.machine(),"python":platform.python_version()}}
    return {"payload":payload,"digest":digest(payload)}

def inspect_profile(profile):
    p=profile.get("payload") if isinstance(profile,dict) else None
    if not isinstance(p,dict) or p.get("schema")!="quenne-multiworkload-profile-v1" or profile.get("digest")!=digest(p):raise ValueError("Profile integrity check failed")
    if p.get("source_sha256")!=source_hashes():raise ValueError("Profile source mismatch")
    keys={f"{t}:{n}" for t in TASKS for n in SIZES}
    if set(p["choices"])!=keys or any(v not in METHODS for v in p["choices"].values()):raise ValueError("Invalid route map")
    return p

def execute_profile(profile,task,values):
    p=inspect_profile(profile);validate(task,values);method=p["choices"][f"{task}:{len(values)}"]
    out=execute(task,method,values);error=max_error(out,oracle(task,values))
    if not acceptable(task,error):raise ValueError("Correctness gate failed; no result released")
    return {"task":task,"method":method,"outputs":out,"max_error":error,"quality_pass":True,
            "note":"CPU-only research computation; correctness check adds overhead."}

def evaluate(profile):
    p=inspect_profile(profile);rows=[];eval_ids=[]
    for j,task in enumerate(TASKS):
        for n in SIZES:
            key=f"{task}:{n}";values=fixture(task,n,EVAL_SEED+j*1000+n)
            eid=digest([task,values]);eval_ids.append(eid)
            expected=oracle(task,values);method=p["choices"][key]
            candidates={}
            for m in METHODS:
                out=execute(task,m,values);err=max_error(out,expected)
                candidates[m]={"quality_pass":acceptable(task,err),"max_error":err,"timing":timed(lambda:execute(task,m,values))}
            rows.append({"context":key,"task":task,"workload":NAMES[task],"engine":ENGINES[task],"cases":n,
                "selected_method":method,"candidates":candidates,"selected_pass":candidates[method]["quality_pass"],
                "selected_output_sha256":digest(execute(task,method,values))})
    overlap=set(p["calibration"]["fixture_hashes"])&set(eval_ids)
    if overlap:raise ValueError("Calibration/evaluation overlap")
    return {"schema":"quenne-multiworkload-report-v1","version":VERSION,"profile_digest":profile["digest"],
        "environment":p["environment"],"protocol":{"calibration_rounds":ROUNDS,"ewma_alpha":ALPHA,"evaluation_seed":EVAL_SEED,
        "warmups":WARMUP,"measured_batches":REPEATS,"fixture_overlap":len(overlap),
        "timing":"validated input + candidate dispatch + requested numerical output; independent oracle outside timing",
        "contexts":len(rows),"candidate_implementations":2},
        "evaluation_fixture_hashes":eval_ids,"source_sha256":p["source_sha256"],"rows":rows,
        "all_selected_correct":all(x["selected_pass"] for x in rows),
        "limitations":["Synthetic input batches, not external field datasets. Previous real-data digit work remains separate.",
           "Specialized CPU formulas compute the same requested outputs but do not reproduce full simulation internals or sampled outcomes.",
           "Profile calibrated on one CPU; no specialized hardware, energy or cross-device advantage.",
           "EWMA is a bounded local estimator, not general machine learning. Runtime oracle overhead is excluded from benchmark.",
           "Choices frozen before evaluation, timing not guaranteed under different load."]}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",type=Path);ap.add_argument("--output-profile",type=Path)
    ap.add_argument("--profile",type=Path);ap.add_argument("--task",choices=TASKS);ap.add_argument("--input",type=Path)
    args=ap.parse_args()
    def read(p):
        with p.open("rb") as f: raw=f.read(262145)
        if len(raw)>262144:raise ValueError("Input exceeds 256 KiB")
        return json.loads(raw)
    try:
        if args.profile or args.input or args.task:
            if not (args.profile and args.task and args.input) or args.output_profile:ap.error("Provide --profile, --task and --input together")
            r=execute_profile(read(args.profile),args.task,read(args.input))
        else:
            profile=calibrate();r=evaluate(profile)
            if args.output_profile:
                with args.output_profile.open("x") as f:json.dump(profile,f,indent=2,allow_nan=False);f.write("\n")
        s=json.dumps(r,indent=2,allow_nan=False)+"\n"
        if args.output:
            with args.output.open("x") as f:f.write(s)
        else:print(s,end="")
        return 0 if r.get("all_selected_correct",r.get("quality_pass",False)) else 1
    except (ValueError,TypeError,KeyError,OSError) as e:ap.error(str(e))
if __name__=="__main__":raise SystemExit(main())

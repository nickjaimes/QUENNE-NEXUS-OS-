"""Bounded practical QUADRA-EDGE workloads; CPU-only, synthetic fixtures."""
import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path
from virtual_engines import execute_kernel
from fusion import run_fusion

VERSION = "1.0.0"
WARMUP = 3
REPEATS = 31
# Eight paired sensor snapshots, milli-units; synthetic, not field measurements.
PAIRS = [(100,100),(500,500),(900,900),(200,600),(800,200),(0,400),(700,500),(1000,0)]
ANGLES = [0,30,45,60,90,120,150,180]
DRIVES = [0,10,20,30,45,60,80,100]
STEPS = 100

def binary_workload(pairs=PAIRS):
    # Two-channel weighted smoothing, exact integral numerator (divide by 4).
    return execute_kernel("binary.matmul", {"left":[[3,1],[1,3]],
        "right":[[x for x,y in pairs],[y for x,y in pairs]]})["matrix"]

def binary_reference():
    return [[3*x+y for x,y in PAIRS],[x+3*y for x,y in PAIRS]]

def photon_workload(pairs=PAIRS):
    # Balanced two-port optical model: differential intensity at dark port.
    return [execute_kernel("photonic.interferometer", {"inputs":[[x,0],[y,0]],
        "stages":[{"a":0,"b":1,"mix_deg":45,"phase_deg":0}]}) for x,y in pairs]

def photon_reference():
    return [(x-y)**2/2_000_000 for x,y in PAIRS]

def quantum_workload(angles=ANGLES):
    # Parameterized Bernoulli scenarios, encoded as circuit state probability.
    # Useful for demonstrating uncertainty sampling, NOT calibrated risk estimates.
    return [execute_kernel("quantum.entangle", {"qubits":3,"angle_deg":a,
        "shots":4096,"seed":2027+i}) for i,a in enumerate(angles)]

def quantum_reference():
    return [math.sin(math.radians(a)/2)**2 for a in ANGLES]

def neuro_workload(drives=DRIVES):
    # Sustained signal event detector; 100-step window, 1 neuron per channel.
    return [execute_kernel("neuromorphic.spiking_network", {"drives":[d],
        "weights":[[0]],"steps":STEPS})["spike_counts"][0] for d in drives]

def neuro_reference():
    # Independent scalar recurrence with geometric closed-form crossing.
    counts=[]
    for d in DRIVES:
        # A constant drive either reaches threshold after k steps or never does.
        crossing=next((k for k in range(1,STEPS+1)
            if (d/100)*(1-.85**k)/(1-.85) >= 1-1e-12),None)
        counts.append(STEPS//crossing if crossing else 0)
    return counts

def fusion_workload(pairs=PAIRS):
    return [run_fusion({"signal_a":a//10,"signal_b":b//10,
        "profile":"balanced","seed":2027+i}) for i,(a,b) in enumerate(pairs)]

def timed(fn,repeats=REPEATS):
    for _ in range(WARMUP): fn()
    samples=[]
    for _ in range(repeats):
        start=time.perf_counter_ns(); fn(); samples.append((time.perf_counter_ns()-start)/1e6)
    ordered=sorted(samples)
    return {"median_ms":round(statistics.median(samples),6),
            "p95_ms":round(ordered[math.ceil(.95*len(samples))-1],6),
            "samples_ms":samples}

def results():
    b=binary_workload(); br=binary_reference()
    p=photon_workload(); pr=photon_reference()
    q=quantum_workload(); qr=quantum_reference()
    n=neuro_workload(); nr=neuro_reference()
    f=fusion_workload()
    p_error=max(abs(v["intensities"][1]-r) for v,r in zip(p,pr))
    residual=max(abs(v["power_residual"]) for v in p)
    probs=[v["probabilities"]["111"] for v in q]
    samples=[v["counts"].get("111",0)/4096 for v in q]
    q_exact=max(abs(a-b) for a,b in zip(probs,qr))
    q_sample=max(abs(a-b) for a,b in zip(samples,qr))
    labels=[d>=45 for d in DRIVES]  # predeclared synthetic test labels
    detected=[count>=30 for count in n]
    low=sum(x["route"]["branch"]=="low_contrast" for x in f)
    shots=sum(x["route"]["shots"] for x in f); caps=sum(x["route"]["shots_cap"] for x in f)
    steps=sum(x["route"]["steps"] for x in f); step_caps=sum(x["route"]["steps_cap"] for x in f)
    common=max(p[i]["intensities"][1] for i in range(3))
    return [
        {"engine":"Binary","workload":"Paired sensor smoothing","cases":len(PAIRS),
         "quality":{"exact_match":b==br,"output_count":16,"max_integer_error":max(abs(x-y) for row,ref in zip(b,br) for x,y in zip(row,ref))},
         "passed":b==br,"baseline":"Direct scalar weighted sum (equivalent result)"},
        {"engine":"Photonic","workload":"Balanced interference / common-mode rejection","cases":len(PAIRS),
         "quality":{"max_intensity_error":p_error,"max_power_residual":residual,"equal_input_dark_port":common},
         "passed":p_error<1e-10 and residual<1e-10 and common<1e-10,
         "baseline":"Analytic dark-port intensity only (less work than full mesh)"},
        {"engine":"Quantum","workload":"Probability scenario sampling","cases":len(ANGLES),
         "quality":{"shots_per_case":4096,"max_probability_error":q_exact,"max_sample_error":q_sample},
         "passed":q_exact<1e-10 and q_sample<.04 and all(sum(v["counts"].values())==4096 for v in q),
         "baseline":"Exact analytic probability (no sampling; not equivalent work)"},
        {"engine":"Neuromorphic","workload":"Sustained signal event detection","cases":len(DRIVES),
         "quality":{"exact_spike_counts":n==nr,"correct_labels":sum(a==b for a,b in zip(labels,detected)),"total_labels":len(labels),"spike_counts":n},
         "passed":n==nr and labels==detected,
         "baseline":"Closed-form constant-drive spike count (less general than recurrent network)"},
        {"engine":"Fusion","workload":"Adaptive allocation on paired signals","cases":len(PAIRS),
         "quality":{"low_contrast_cases":low,"shots_used":shots,"shots_cap":caps,"steps_used":steps,"steps_cap":step_caps,
                    "max_optical_residual":max(abs(x["summary"]["optical_power_residual"]) for x in f)},
         "passed":0<low<len(f) and shots<caps and steps<step_caps and all(abs(x["summary"]["quantum_probability_sum"]-1)<1e-10 and abs(x["summary"]["optical_power_residual"])<1e-10 for x in f),
         "baseline":"Fixed full work-unit cap; no timed equivalent baseline"},
    ]

def report(repeats=REPEATS):
    if type(repeats) is not int or not 5<=repeats<=101: raise ValueError("repeats must be 5–101")
    rows=results()
    for row,(fn,ref) in zip(rows,[(binary_workload,binary_reference),(photon_workload,photon_reference),
            (quantum_workload,quantum_reference),(neuro_workload,neuro_reference),(fusion_workload,None)]):
        row["timing"]=timed(fn,repeats)
        row["reference_timing"]=timed(ref,repeats) if ref else None
    here=Path(__file__).resolve().parent
    return {"schema":"quenne-practical-benchmark-v1","version":VERSION,"environment":{
        "system":platform.system(),"architecture":platform.machine(),"python":platform.python_version()},
        "source_sha256":{name:hashlib.sha256((here/name).read_bytes()).hexdigest() for name in
        ["practical_benchmarks.py","virtual_engines.py","fusion.py","virtual_quadra.py","hypercore.py"]},
        "protocol":{"warmup_batches":WARMUP,"measured_batches":repeats,"timing_unit":"ms per complete batch of eight cases",
        "clock":"perf_counter_ns","p95":"nearest rank","synthetic_fixtures":True},
        "all_passed":all(x["passed"] for x in rows),"rows":rows,
        "limitations":["Single development executor; wall time varies by host, load and runtime.",
        "References are analytic/CPU checks; some do less work and timings are not speedup claims.",
        "No field-data accuracy, real accelerator performance, energy savings, or production qualification.",
        "Fusion counters are requested work units, not measured energy or speed improvements.",
        "Fixed synthetic labels are not a trained model or independent field validation."]}

def run_application(data):
    """Explicit opt-in bounded numerical tool; no external I/O or control."""
    if not isinstance(data,dict) or set(data)!={"pairs","angles_deg","drives"}:
        raise ValueError("Expected pairs, angles_deg, drives")
    def vector(v,limit):
        if not isinstance(v,list) or not 1<=len(v)<=16 or any(type(x) is not int or not 0<=x<=limit for x in v):
            raise ValueError("Expected 1–16 bounded integer values")
        return list(v)
    pairs=data["pairs"]
    if not isinstance(pairs,list) or not 1<=len(pairs)<=16:
        raise ValueError("Expected 1–16 paired sensor inputs")
    pairs=[vector(p,1000) for p in pairs]
    if any(len(p)!=2 for p in pairs): raise ValueError("Expected exactly two channels")
    angles=vector(data["angles_deg"],180); drives=vector(data["drives"],100)
    b=binary_workload(pairs); p=photon_workload(pairs); q=quantum_workload(angles); n=neuro_workload(drives)
    return {"schema":"quenne-practical-application-v1","backend":"local CPU",
        "smoothed_pairs":[[x/4,y/4] for x,y in zip(*b)],
        "differential_intensity":[v["intensities"][1] for v in p],
        "probability_scenarios":[{"angle_deg":a,"theoretical":v["probabilities"]["111"],
            "sample_fraction":v["counts"].get("111",0)/4096} for a,v in zip(angles,q)],
        "sustained_event_detector":[{"drive":d,"spike_count":c,"event":c>=30} for d,c in zip(drives,n)],
        "limitations":"Uncalibrated numerical models; not a safety decision, physical optical measurement or real quantum sample."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats",type=int,default=REPEATS)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--input",type=Path,help="Run practical workloads on bounded JSON input instead of benchmark")
    args=parser.parse_args()
    if args.input:
        with args.input.open("rb") as f: raw=f.read(16385)
        if len(raw)>16384: parser.error("Input exceeds 16 KiB")
        try: result=run_application(json.loads(raw))
        except (ValueError,TypeError) as error: parser.error(str(error))
    else: result=report(args.repeats)
    rendered=json.dumps(result,indent=2,allow_nan=False)+"\n"
    if args.output:
        with args.output.open("x") as out: out.write(rendered)
    else: print(rendered,end="")
    return 0 if args.input or result["all_passed"] else 1

if __name__=="__main__":sys.exit(main())

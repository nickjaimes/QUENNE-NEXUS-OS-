"""QUADRA-EDGE real-data pilot: optical handwritten-digit recognition.
CPU simulation/feature research; no specialized hardware or production claims.
"""
import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import sys
import time
from pathlib import Path
from virtual_engines import execute_kernel

VERSION="1.0.0"
DATASET="sklearn.datasets.load_digits (UCI Optical Recognition of Handwritten Digits subset)"
MODES=("raw","binary","photonic","quantum","neuromorphic","quadra_fusion")
SEED=20270102
REPEATS=9
WARMUP=2
BATCH=64

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def load_data():
    import sklearn
    from sklearn.datasets import load_digits
    d=load_digits()
    rows=[[int(x) for x in row] for row in d.data]
    labels=[int(y) for y in d.target]
    if len(rows)!=1797 or len(labels)!=len(rows) or any(len(x)!=64 or any(not 0<=v<=16 for v in x) for x in rows):
        raise ValueError("Unexpected digits dataset shape or value range")
    return rows,labels,sklearn.__version__

def split(labels):
    train=[];test=[]
    for label in range(10):
        ids=[i for i,y in enumerate(labels) if y==label]
        random.Random(SEED+label).shuffle(ids)
        n=max(1,round(len(ids)*.2))
        test.extend(ids[:n]);train.extend(ids[n:])
    return sorted(train),sorted(test)

def binary_features(row):
    patches=[[row[(r+dr)*8+c+dc] for dr in (0,1) for dc in (0,1)]
             for r in range(0,8,2) for c in range(0,8,2)]
    sums=execute_kernel("binary.matmul",{"left":[[1,1,1,1]],"right":[list(x) for x in zip(*patches)]})["matrix"][0]
    return [v/64 for v in sums]

def photon_features(p):
    values=[]
    for i in (0,8):
        fields=[[round(1000*v),0] for v in p[i:i+8]]
        stages=[{"a":j,"b":j+1,"mix_deg":45,"phase_deg":0} for j in range(0,8,2)]
        out=execute_kernel("photonic.interferometer",{"inputs":fields,"stages":stages})
        values+= [max(0,min(1,2*out["intensities"][j])) for j in (1,3,5,7)]
    return values

def quadrants(p):
    return [sum(p[i] for i in ids)/4 for ids in ([0,1,4,5],[2,3,6,7],[8,9,12,13],[10,11,14,15])]

def quantum_features(q,index):
    vals=[]
    for j,v in enumerate(q):
        out=execute_kernel("quantum.entangle",{"qubits":2,"angle_deg":round(180*v),"shots":64,"seed":SEED+4*index+j})
        vals.append(out["counts"].get("11",0)/64)
    return vals

def neuro_features(q):
    out=execute_kernel("neuromorphic.spiking_network",{"drives":[round(100*v) for v in q],
        "weights":[[0]*4 for _ in range(4)],"steps":40})
    return [v/40 for v in out["spike_counts"]]

def features(row,index):
    p=binary_features(row);q=quadrants(p)
    ph=photon_features(p);qu=quantum_features(q,index);ne=neuro_features(q)
    # Equal total squared-distance weight per feature block, no learned weighting.
    fused=[x/math.sqrt(len(group)) for group in (p,ph,qu,ne) for x in group]
    return {"raw":[x/16 for x in row],"binary":p,"photonic":ph,"quantum":qu,"neuromorphic":ne,"quadra_fusion":fused}

def mode_features(mode,row,index):
    if mode=="raw": return [x/16 for x in row]
    p=binary_features(row)
    if mode=="binary": return p
    if mode=="photonic": return photon_features(p)
    q=quadrants(p)
    if mode=="quantum": return quantum_features(q,index)
    if mode=="neuromorphic": return neuro_features(q)
    if mode=="quadra_fusion":
        return [x/math.sqrt(len(g)) for g in (p,photon_features(p),quantum_features(q,index),neuro_features(q)) for x in g]
    raise ValueError("Unknown mode")

def fit(xs,ys):
    return [[statistics.mean(row[j] for row,y in zip(xs,ys) if y==k)
             for j in range(len(xs[0]))] for k in range(10)]

def predict(x,centroids):
    return min(range(10),key=lambda k:math.fsum((a-b)**2 for a,b in zip(x,centroids[k])))

def metrics(ys,ps):
    cm=[[0]*10 for _ in range(10)]
    for a,b in zip(ys,ps): cm[a][b]+=1
    n=len(ys);correct=sum(cm[i][i] for i in range(10))
    return {"correct":correct,"total":n,"accuracy":correct/n,
            "balanced_accuracy":statistics.mean(cm[i][i]/sum(cm[i]) for i in range(10)),
            "confusion_matrix":cm,"prediction_sha256":digest(ps)}

def timing(fn):
    for _ in range(WARMUP):fn()
    elapsed=[]
    for _ in range(REPEATS):
        t=time.perf_counter_ns();fn();elapsed.append((time.perf_counter_ns()-t)/1e6)
    return {"median_ms":statistics.median(elapsed),"p95_ms":sorted(elapsed)[math.ceil(.95*len(elapsed))-1],
            "samples_ms":elapsed}

def benchmark():
    rows,labels,skver=load_data()
    train,test=split(labels)
    # Extract once for held-out quality; training sees no held-out labels/features.
    extracted=[features(row,i) for i,row in enumerate(rows)]
    models={}
    stats=[]
    for mode in MODES:
        model=fit([extracted[i][mode] for i in train],[labels[i] for i in train])
        models[mode]=model
        pred=[predict(extracted[i][mode],model) for i in test]
        m=metrics([labels[i] for i in test],pred)
        # Same first 64 chronologically indexed holdout items for every mode/device.
        def batch():return [predict(mode_features(mode,rows[i],i),model) for i in test[:BATCH]]
        t=timing(batch)
        stats.append({"mode":mode,"dimensions":len(extracted[0][mode]),**m,"timing":t})
    root=Path(__file__).resolve().parent
    return {"schema":"quenne-quadra-realworld-v1","version":VERSION,
            "dataset":{"name":DATASET,"source":"https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html",
            "samples":len(rows),"dimensions":64,"train":len(train),"test":len(test),"sha256":digest([rows,labels]),
            "split_sha256":digest([train,test]),"subset_note":"Internal holdout of sklearn copy of UCI test set; writer IDs unavailable; not external validation."},
            "protocol":{"seed":SEED,"batch_size":BATCH,"warmups":WARMUP,"repeats":REPEATS,
            "timing":"feature extraction plus centroid prediction; milliseconds per 64 held-out cases; training excluded",
            "classifier":"nearest class centroid (Euclidean); fixed feature transforms; no tuning"},
            "source_sha256":{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ("realworld_benchmark.py","virtual_engines.py","hypercore.py")},
            "environment":{"system":platform.system(),"architecture":platform.machine(),"python":platform.python_version(),"sklearn":skver},
            "results":stats,"limitations":["CPU only. No physical accelerators or energy measurements.",
             "Internal holdout of one dataset; no external or writer-disjoint validation.",
             "Fused representation is fixed block-weighted features, not the prior adaptive routing policy.",
             "Nearest-centroid classifier is a simple baseline, not a state-of-the-art recognition system."]}

def compare(a,b):
    """Reject mismatched inputs, protocol, code, and predictions; receipts are self-reported."""
    if a.get("schema")!="quenne-quadra-realworld-v1" or b.get("schema")!=a["schema"]:
        raise ValueError("Unrecognized receipt schema")
    for field in ("version","dataset","protocol","source_sha256"):
        if a[field]!=b[field]:raise ValueError("Incompatible "+field)
    for r in (a,b):
        if [row["mode"] for row in r["results"]]!=list(MODES): raise ValueError("Unexpected modes")
        for row in r["results"]:
            t=row["timing"];v=t["samples_ms"]
            if len(v)!=REPEATS or any(type(x) not in (float,int) or not math.isfinite(x) or x<=0 for x in v):
                raise ValueError("Invalid timing samples")
            if not math.isclose(t["median_ms"],statistics.median(v),rel_tol=1e-12) or not math.isclose(t["p95_ms"],sorted(v)[-1],rel_tol=1e-12):
                raise ValueError("Inconsistent timing summary")
    out=[]
    for x,y in zip(a["results"],b["results"]):
        if any(x[k]!=y[k] for k in ("mode","dimensions","prediction_sha256","confusion_matrix","correct","total","accuracy","balanced_accuracy")):
            raise ValueError("Numerical results differ: "+x["mode"])
        out.append({"mode":x["mode"],"a_median_ms":x["timing"]["median_ms"],"b_median_ms":y["timing"]["median_ms"],
                    "b_over_a":y["timing"]["median_ms"]/x["timing"]["median_ms"]})
    return {"a_environment":a["environment"],"b_environment":b["environment"],"timings":out,
            "status":"compatible self-reported receipts; not independently authenticated hardware evidence"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path)
    p.add_argument("--compare",nargs=2,type=Path)
    args=p.parse_args()
    if args.compare:
        def read(path):
            with path.open("rb") as f: raw=f.read(262145)
            if len(raw)>262144:raise ValueError("Receipt exceeds 256 KiB")
            return json.loads(raw)
        try:r=compare(*map(read,args.compare))
        except (ValueError,KeyError,TypeError,OSError) as e:p.error(str(e))
    else:r=benchmark()
    content=json.dumps(r,indent=2,allow_nan=False)+"\n"
    if args.output:
        with args.output.open("x") as f:f.write(content)
    else:print(content,end="")
if __name__=="__main__":main()

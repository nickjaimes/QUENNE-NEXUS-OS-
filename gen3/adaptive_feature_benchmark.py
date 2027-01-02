"""QUADRA-EDGE adaptive feature and engine selection; CPU research only."""
import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import time
from pathlib import Path
import realworld_benchmark as rw

VERSION="1.0.0"
SEED=20270103
THRESHOLDS=(.02,.05,.10,.15,.25,.40,.60,1.01)
CANDIDATES=("raw","raw16","raw32","raw48","binary","photonic","quantum","neuromorphic","quadra_fusion","raw_binary")
BATCH=64
REPEATS=15
WARMUP=3
TOLERANCE=.01

def inner_split(train,labels):
    fit=[]; val=[]
    for k in range(10):
        ids=[i for i in train if labels[i]==k]
        random.Random(SEED+k).shuffle(ids)
        n=max(1,round(.25*len(ids)))
        val+=ids[:n];fit+=ids[n:]
    return sorted(fit),sorted(val)

def fisher_rank(rows,labels):
    """Between-class / within-class variance; fit records only."""
    scores=[]
    for j in range(64):
        groups=[[row[j] for row,y in zip(rows,labels) if y==k] for k in range(10)]
        mean=statistics.mean(row[j] for row in rows)
        between=sum(len(g)*(statistics.mean(g)-mean)**2 for g in groups)
        means=[statistics.mean(g) for g in groups]
        within=sum(sum((v-m)**2 for v in g) for g,m in zip(groups,means))
        scores.append(between/(within+1e-9))
    return sorted(range(64),key=lambda j:(-scores[j],j))

def mapped(name,feature_dict,rank):
    if name in ("raw16","raw32","raw48"):
        return [feature_dict["raw"][j] for j in rank[:int(name[3:])]]
    if name=="raw_binary":
        return [v/8 for v in feature_dict["raw"]]+[v/4 for v in feature_dict["binary"]]
    return feature_dict[name]

def extract(name,row,index,rank):
    if name in ("raw16","raw32","raw48"):
        return [row[j]/16 for j in rank[:int(name[3:])]]
    if name=="raw_binary":
        return [v/128 for v in row]+[v/4 for v in rw.binary_features(row)]
    return rw.mode_features(name,row,index)

def predict_margin(x,centroids):
    distances=sorted((math.fsum((a-b)**2 for a,b in zip(x,c)),k) for k,c in enumerate(centroids))
    best,second=distances[:2]
    return best[1],max(0,(second[0]-best[0])/(second[0]+1e-12))

def route_from_cached(base,fallback,threshold):
    if len(base)!=len(fallback):raise ValueError("Mismatched predictions")
    return [(b[0],False) if b[1]>=threshold else (f[0],True) for b,f in zip(base,fallback)]

def route_one(policy,row,index,rank,models):
    base=policy["base"]
    pred,margin=predict_margin(extract(base,row,index,rank),models[base])
    if policy["fallback"] is not None and margin<policy["threshold"]:
        fb=policy["fallback"]
        return rw.predict(extract(fb,row,index,rank),models[fb]),True
    return pred,False

def timed(fn):
    for _ in range(WARMUP):fn()
    samples=[]
    for _ in range(REPEATS):
        tick=time.perf_counter_ns();fn();samples.append((time.perf_counter_ns()-tick)/1e6)
    return {"median_ms":statistics.median(samples),"p95_ms":sorted(samples)[math.ceil(.95*len(samples))-1],"samples_ms":samples}

def choose_policy(preds,labels,latencies):
    """Score only validation data; use conservative raw accuracy floor."""
    raw_correct=sum(p[0]==y for p,y in zip(preds["raw"],labels))
    required=math.ceil(raw_correct-TOLERANCE*len(labels))
    trials=[]
    for base in CANDIDATES:
        correct=sum(p[0]==y for p,y in zip(preds[base],labels))
        trials.append({"base":base,"fallback":None,"threshold":0.0,"correct":correct,"total":len(labels),
                       "fallback_count":0,"estimated_median_ms":latencies[base],"eligible":correct>=required})
    # Cascades are optional, not forced. Stage one is a low-dimensional cheap candidate.
    for base in ("raw16","raw32","binary"):
        for fb in CANDIDATES:
            if fb==base:continue
            for threshold in THRESHOLDS:
                routed=route_from_cached(preds[base],preds[fb],threshold)
                n=sum(flag for _,flag in routed)
                # Exclude degenerate all/none routing: static alternatives already scored.
                if not 0<n<len(labels):continue
                correct=sum(p==y for (p,_),y in zip(routed,labels))
                cost=latencies[base]+n/len(labels)*latencies[fb]
                trials.append({"base":base,"fallback":fb,"threshold":threshold,"correct":correct,"total":len(labels),
                               "fallback_count":n,"estimated_median_ms":cost,"eligible":correct>=required})
    def order(t):return (t["estimated_median_ms"],-t["correct"],t["base"],t["fallback"] or "",t["threshold"])
    eligible=[t for t in trials if t["eligible"]]
    selected=min(eligible,key=order)
    cascades=[t for t in eligible if t["fallback"]]
    best_cascade=min(cascades,key=order) if cascades else None
    return selected,best_cascade,trials,required

def run(model_output=None):
    rows,labels,skver=rw.load_data();train,test=rw.split(labels)
    fit_ids,val=inner_split(train,labels)
    rank=fisher_rank([rows[i] for i in fit_ids],[labels[i] for i in fit_ids])
    # No outer holdout feature extraction, prediction or scoring before selection.
    cached={i:rw.features(rows[i],i) for i in fit_ids+val}
    models={};preds={};latencies={};val_metrics=[]
    for name in CANDIDATES:
        models[name]=rw.fit([mapped(name,cached[i],rank) for i in fit_ids],[labels[i] for i in fit_ids])
        preds[name]=[predict_margin(mapped(name,cached[i],rank),models[name]) for i in val]
        t=timed(lambda:[predict_margin(extract(name,rows[i],i,rank),models[name]) for i in val[:BATCH]])
        latencies[name]=t["median_ms"]
        val_metrics.append({"name":name,"dimensions":len(mapped(name,cached[val[0]],rank)),
            "correct":sum(p[0]==labels[i] for p,i in zip(preds[name],val)),"total":len(val),"timing":t})
    policy,cascade,trials,floor=choose_policy(preds,[labels[i] for i in val],latencies)
    evaluations=[]
    specs=[("raw_baseline",{"base":"raw","fallback":None,"threshold":0.0}),
           ("fixed_fusion",{"base":"quadra_fusion","fallback":None,"threshold":0.0}),
           ("selected_policy",policy)]
    if cascade and cascade!=policy:specs.append(("best_eligible_cascade",cascade))
    for name,p in specs:
        def batch(ids):return [route_one(p,rows[i],i,rank,models) for i in ids]
        out=batch(test);metrics=rw.metrics([labels[i] for i in test],[x[0] for x in out])
        n=sum(x[1] for x in out)
        t=timed(lambda:batch(test[:BATCH]))
        evaluations.append({"name":name,"policy":{"base":p["base"],"fallback":p["fallback"],"threshold":p["threshold"]},
            **metrics,"fallback_count":n,"base_count":len(test)-n,"timing":t})
    root=Path(__file__).resolve().parent
    if model_output is not None:
        selected_models={k:models[k] for k in (policy["base"],policy["fallback"]) if k is not None}
        payload={"schema":"quenne-adaptive-model-v1","policy":{k:policy[k] for k in ("base","fallback","threshold")},
                 "rank":rank,"models":selected_models,"dataset_sha256":rw.digest([rows,labels]),
                 "source_sha256":{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ("adaptive_feature_benchmark.py","realworld_benchmark.py","virtual_engines.py","hypercore.py")}}
        model_output.write(json.dumps({"payload":payload,"digest":rw.digest(payload)},indent=2,allow_nan=False)+"\n")
    return {"schema":"quenne-adaptive-feature-v1","version":VERSION,"dataset":{
        "name":rw.DATASET,"samples":len(rows),"fit":len(fit_ids),"validation":len(val),"historical_holdout":len(test),
        "sha256":rw.digest([rows,labels]),"split_sha256":rw.digest([fit_ids,val,test]),
        "holdout_note":"Previously examined holdout from realworld pilot; exploratory reuse, not a fresh independent confirmation."},
        "protocol":{"seed":SEED,"accuracy_tolerance":TOLERANCE,"required_validation_correct":floor,
        "thresholds":list(THRESHOLDS),"batch_size":BATCH,"warmups":WARMUP,"repeats":REPEATS,
        "timing":"feature extraction + centroid margin decision, including fallback when invoked; 64 records; p95 nearest rank",
        "selection":"minimum estimated validation median cost among eligible static and nondegenerate cascades; estimated by base median + fallback fraction × fallback median"},
        "source_sha256":{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ("adaptive_feature_benchmark.py","realworld_benchmark.py","virtual_engines.py","hypercore.py")},
        "environment":{"system":platform.system(),"architecture":platform.machine(),"python":platform.python_version(),"sklearn":skver},
        "feature_rank":rank,"validation_candidates":val_metrics,"trials":trials,"selected_policy":policy,
        "best_eligible_cascade":cascade,"evaluations":evaluations,
        "limits":["Previously examined holdout; no independent confirmation or writer-disjoint split.",
           "CPU timings vary; selection uses estimated measured validation cost rather than hardware energy.",
           "No physical accelerators, online learning, or guaranteed speed/accuracy on other tasks.",
           "Each model fit on same inner fit partition, not refit after validation; prior pilot used a larger training set."]}

DIMENSIONS={"raw":64,"raw16":16,"raw32":32,"raw48":48,"binary":16,"photonic":8,
            "quantum":4,"neuromorphic":4,"quadra_fusion":32,"raw_binary":80}
def predict_user(model,rows):
    """Local bounded inference with model integrity check (not a signature)."""
    payload=model.get("payload") if isinstance(model,dict) else None
    if not isinstance(payload,dict) or payload.get("schema")!="quenne-adaptive-model-v1" or model.get("digest")!=rw.digest(payload):
        raise ValueError("Invalid model or digest")
    p=payload["policy"];rank=payload["rank"];models=payload["models"]
    if not isinstance(rank,list) or any(type(x) is not int for x in rank) or sorted(rank)!=list(range(64)):
        raise ValueError("Invalid feature rank")
    if not isinstance(p,dict) or set(p)!={"base","fallback","threshold"} or p["base"] not in CANDIDATES or (p["fallback"] is not None and p["fallback"] not in CANDIDATES):
        raise ValueError("Invalid policy")
    if p["fallback"]==p["base"] or p["threshold"] not in (0.0,*THRESHOLDS):
        raise ValueError("Invalid threshold or fallback")
    if p["fallback"] is None and p["threshold"]!=0.0:raise ValueError("Invalid static policy")
    required={k for k in (p["base"],p["fallback"]) if k is not None}
    if not isinstance(models,dict) or set(models)!=required:raise ValueError("Invalid centroid set")
    for name,m in models.items():
        if not isinstance(m,list) or len(m)!=10 or any(not isinstance(c,list) or len(c)!=DIMENSIONS[name] or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in c) for c in m):
            raise ValueError("Invalid centroid dimensions or values")
    if not isinstance(rows,list) or not 1<=len(rows)<=64 or any(not isinstance(row,list) or len(row)!=64 or any(type(x) is not int or not 0<=x<=16 for x in row) for row in rows):
        raise ValueError("Expected 1–64 images, each 64 integer pixel values 0–16")
    root=Path(__file__).resolve().parent
    expected={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in ("adaptive_feature_benchmark.py","realworld_benchmark.py","virtual_engines.py","hypercore.py")}
    if payload.get("source_sha256")!=expected:raise ValueError("Model source hashes do not match runtime")
    return [{"prediction":pred,"route":p["fallback"] if used else p["base"]} for i,row in enumerate(rows) for pred,used in [route_one(p,row,i,rank,models)]]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path);p.add_argument("--output-model",type=Path)
    p.add_argument("--model",type=Path);p.add_argument("--predict",type=Path);args=p.parse_args()
    def read(path):
        with path.open("rb") as f:raw=f.read(262145)
        if len(raw)>262144:raise ValueError("Input exceeds 256 KiB")
        return json.loads(raw)
    try:
        if args.model or args.predict:
            if not (args.model and args.predict) or args.output_model:p.error("Use --model and --predict together")
            report={"predictions":predict_user(read(args.model),read(args.predict)),"status":"experimental digit recognition"}
        elif args.output_model:
            with args.output_model.open("x") as f:report=run(f)
        else:report=run()
        s=json.dumps(report,indent=2,allow_nan=False)+"\n"
        if args.output:
            with args.output.open("x") as f:f.write(s)
        else: print(s,end="")
    except (ValueError,TypeError,KeyError,OSError) as error:p.error(str(error))
if __name__=="__main__":main()

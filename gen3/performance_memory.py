"""Local versioned QUADRA performance memory; explicit operator lifecycle."""
import argparse
import copy
import hmac
import json
import math
import platform
import sqlite3
import statistics
import time
from pathlib import Path
import multiworkload_intelligence as mw

VERSION="1.0.0"
REPEATS=11
BATCHES=3
MAX_REGRESSION=1.10
MIN_GAIN_RATIO=.95
GENESIS="0"*64

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def compared_profile(profile):
    p=mw.inspect_profile(profile)
    env={"system":platform.system(),"architecture":platform.machine(),"python":platform.python_version()}
    if p["environment"]!=env:raise ValueError("Calibrate on this runtime first")
    for key,chosen in p["choices"].items():
        state=p["states"][key][chosen];samples=state["samples_ms"]
        if state["quality_pass"] is not True or len(samples)<mw.ROUNDS or any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in samples):
            raise ValueError("Unqualified selected route")
        ewma=None
        for x in samples:ewma=x if ewma is None else mw.ALPHA*x+(1-mw.ALPHA)*ewma
        if not math.isclose(ewma,state["ewma_ms"],rel_tol=1e-12):raise ValueError("Inconsistent EWMA")
    return p

def compare_profiles(old,new,seed):
    a,b=compared_profile(old),compared_profile(new)
    contexts=[];used=set(a["calibration"]["fixture_hashes"])|set(b["calibration"]["fixture_hashes"])
    for j,task in enumerate(mw.TASKS):
        for n in mw.SIZES:
            key=f"{task}:{n}";before=a["choices"][key];after=b["choices"][key]
            batches=[]
            for k in range(BATCHES):
                values=mw.fixture(task,n,seed+j*1000+n*20+k);ident=mw.digest([task,values])
                if ident in used:raise ValueError("Repeated validation batch")
                used.add(ident);expected=mw.oracle(task,values)
                methods=list(dict.fromkeys([before,after]));samples={m:[] for m in methods};quality={}
                for m in methods:
                    out=mw.execute(task,m,values);err=mw.max_error(out,expected)
                    quality[m]={"passed":mw.acceptable(task,err),"max_error":err if math.isfinite(err) else None}
                    mw.execute(task,m,values)
                # Paired, alternated rounds; identical route shares measurement rather than noise.
                for i in range(REPEATS):
                    for m in (methods if i%2==0 else methods[::-1]):
                        tick=time.perf_counter_ns();mw.execute(task,m,values);elapsed=(time.perf_counter_ns()-tick)/1e6
                        samples[m].append(elapsed)
                med={m:statistics.median(v) for m,v in samples.items()}
                batches.append({"fixture_hash":ident,"quality":quality,"samples_ms":samples,"medians_ms":med,
                                "ratio":med[after]/med[before] if med[before]>0 else None})
            ratio=statistics.median(x["ratio"] for x in batches)
            contexts.append({"context":key,"before":before,"after":after,"changed":before!=after,"median_ratio":ratio,
                             "quality_pass":all(v["passed"] for x in batches for v in x["quality"].values()),"batches":batches})
    changed=[x for x in contexts if x["changed"]]
    quality=all(x["quality_pass"] for x in contexts)
    regression=any(x["median_ratio"]>MAX_REGRESSION for x in contexts)
    ratio=math.exp(statistics.mean(math.log(x["median_ratio"]) for x in changed)) if changed else 1.
    eligible=bool(changed) and quality and not regression and ratio<=MIN_GAIN_RATIO
    reason=("eligible" if eligible else "quality_failure" if not quality else "regression" if regression else "no_route_change" if not changed else "gain_below_threshold")
    return {"seed":seed,"contexts":contexts,"quality_pass":quality,"regression":regression,"changed_routes":len(changed),
            "changed_geomean_ratio":ratio,"eligible":eligible,"reason":reason,"thresholds":{"max_context_ratio":MAX_REGRESSION,"max_changed_geomean":MIN_GAIN_RATIO},
            "protocol":{"batches_per_context":BATCHES,"repeats":REPEATS,"timing":"paired alternating candidate calls; numerical oracle excluded; unchanged routes measured once"}}

class Memory:
    def __init__(self,path,create=False):
        self.path=Path(path).resolve()
        if create and self.path.exists():raise ValueError("Refusing to overwrite memory database")
        if not create and not self.path.is_file():raise ValueError("Memory database not found")
        uri=self.path.as_uri()+"?mode="+("rwc" if create else "rw")
        self.db=sqlite3.connect(uri,uri=True,timeout=10,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA synchronous=FULL")
        if create:
            self.db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE versions(id INTEGER PRIMARY KEY,profile TEXT NOT NULL,digest TEXT NOT NULL);
            CREATE TABLE events(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,body TEXT NOT NULL,previous TEXT NOT NULL,hash TEXT NOT NULL UNIQUE);
            PRAGMA user_version=1;
            COMMIT;""")
        elif self.db.execute("PRAGMA user_version").fetchone()[0]!=1:
            self.db.close();raise ValueError("Unsupported memory schema")
    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def _txn(self,fn):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            r=fn();self.db.execute("COMMIT");return r
        except BaseException:self.db.execute("ROLLBACK");raise
    def _add_version(self,profile):
        compared_profile(profile)
        row=self.db.execute("INSERT INTO versions(profile,digest) VALUES(?,?)",(canonical(profile),profile["digest"]))
        return row.lastrowid
    def _event(self,kind,body):
        last=self.db.execute("SELECT id,hash FROM events ORDER BY id DESC LIMIT 1").fetchone()
        seq=last["id"]+1 if last else 1;prev=last["hash"] if last else GENESIS
        h=mw.digest({"id":seq,"kind":kind,"body":body,"previous":prev})
        self.db.execute("INSERT INTO events VALUES(?,?,?,?,?)",(seq,kind,canonical(body),prev,h))
        return h
    def _replay(self):
        versions={row["id"]:json.loads(row["profile"]) for row in self.db.execute("SELECT * FROM versions")}
        for row in self.db.execute("SELECT * FROM versions"):
            p=versions[row["id"]];compared_profile(p)
            if row["digest"]!=p["digest"]:raise ValueError("Stored profile digest mismatch")
        events=[];prev=GENESIS;active=None;activation=None;approved=[];pending={};seen_versions=set()
        for row in self.db.execute("SELECT * FROM events ORDER BY id"):
            body=json.loads(row["body"]);kind=row["kind"];seq=row["id"]
            if seq!=len(events)+1 or row["previous"]!=prev or mw.digest({"id":seq,"kind":kind,"body":body,"previous":prev})!=row["hash"]:raise ValueError("Invalid event chain")
            if kind in ("initialize","proposal"):
                vid=body["version"]
                if vid in seen_versions or vid not in versions or body["profile_digest"]!=versions[vid]["digest"]:raise ValueError("Unbound profile version")
                seen_versions.add(vid)
            if kind=="initialize":
                if active is not None or seq!=1:raise ValueError("Duplicate initialization")
                active=body["version"];activation=row["hash"];approved.append(active)
            elif kind=="proposal":
                if active!=body["parent"] or activation!=body["activation"]:raise ValueError("Stale proposal in history")
                pending[body["version"]]=(row["hash"],body)
            elif kind=="promote":
                entry=pending.pop(body["version"],None)
                if not entry or entry[0]!=body["approval"] or not entry[1]["gate"]["eligible"] or active!=entry[1]["parent"] or activation!=entry[1]["activation"]:raise ValueError("Invalid promotion history")
                active=body["version"];activation=row["hash"];approved.append(active)
            elif kind=="rollback":
                if len(approved)<2 or approved[-2]!=body["version"] or active!=body["from"] or body["activation"]!=activation:raise ValueError("Invalid rollback history")
                approved.pop();active=body["version"];activation=row["hash"]
            elif kind=="monitor":
                if active!=body["version"] or body["activation"]!=activation:raise ValueError("Invalid monitor history")
            else:raise ValueError("Unknown event")
            events.append({"id":seq,"kind":kind,"body":body,"previous":prev,"hash":row["hash"]});prev=row["hash"]
        if set(versions)!=seen_versions:raise ValueError("Unbound version record")
        return {"active":active,"activation":activation,"versions":versions,"events":events,"approved":approved,"pending":pending}
    def initialize(self,profile):
        def fn():
            if self._replay()["events"]:raise ValueError("Already initialized")
            compared_profile(profile)
            # Independent runtime check on each selected route before registration.
            for j,task in enumerate(mw.TASKS):
                for n in mw.SIZES:mw.execute_profile(profile,task,mw.fixture(task,n,20280101+j*1000+n))
            v=self._add_version(profile);self._event("initialize",{"version":v,"profile_digest":profile["digest"]});return v
        return self._txn(fn)
    def status(self):
        s=self._replay()
        return {"active_version":s["active"],"activation":s["activation"],"versions":[{"version":v,"profile_digest":p["digest"],"choices":p["payload"]["choices"]} for v,p in sorted(s["versions"].items())],
                "events":s["events"],"chain_verified":True}
    def propose(self,candidate):
        compared_profile(candidate)
        def fn():
            s=self._replay();active=s["active"]
            if active is None:raise ValueError("Initialize first")
            # Different seed family from calibration and earlier evaluation; changes per proposal number.
            seed=20290101+10000*len(s["versions"])
            gate=compare_profiles(s["versions"][active],candidate,seed)
            v=self._add_version(candidate)
            token=self._event("proposal",{"version":v,"parent":active,"activation":s["activation"],"profile_digest":candidate["digest"],"gate":gate})
            return {"version":v,"eligible":gate["eligible"],"reason":gate["reason"],"approval":token if gate["eligible"] else None,"gate":gate}
        return self._txn(fn)
    def promote(self,version,approval):
        def fn():
            s=self._replay();entry=s["pending"].get(version)
            if not entry or not isinstance(approval,str) or not hmac.compare_digest(entry[0],approval) or not entry[1]["gate"]["eligible"] or s["active"]!=entry[1]["parent"] or s["activation"]!=entry[1]["activation"]:raise ValueError("Rejected, stale, missing or already used approval")
            self._event("promote",{"version":version,"approval":approval});return version
        return self._txn(fn)
    def rollback_preview(self):
        s=self._replay()
        if len(s["approved"])<2:raise ValueError("No earlier active profile")
        body={"version":s["approved"][-2],"from":s["active"],"activation":s["activation"]}
        return {**body,"approval":mw.digest({"action":"rollback",**body})}
    def rollback(self,approval):
        def fn():
            body=self.rollback_preview()
            if not isinstance(approval,str) or not hmac.compare_digest(body["approval"],approval):raise ValueError("Invalid or stale rollback approval")
            del body["approval"];self._event("rollback",body);return body["version"]
        return self._txn(fn)
    def monitor(self):
        def fn():
            s=self._replay()
            if len(s["approved"])<2:raise ValueError("No preceding active version to compare")
            old=s["approved"][-2];active=s["active"]
            gate=compare_profiles(s["versions"][old],s["versions"][active],20310101+10000*len(s["events"]))
            self._event("monitor",{"version":active,"activation":s["activation"],"reference":old,"gate":gate})
            return {"regression":gate["regression"] or not gate["quality_pass"],"gate":gate}
        return self._txn(fn)
    def run(self,task,values):
        # A consistent read snapshot; approval/rollback in another process cannot alter in-flight selection.
        self.db.execute("BEGIN")
        try:
            s=self._replay();p=s["versions"][s["active"]];result=mw.execute_profile(p,task,values)
            self.db.execute("COMMIT");return {"active_version":s["active"],**result}
        except BaseException:self.db.execute("ROLLBACK");raise

def read(path):
    with Path(path).open("rb") as f:raw=f.read(262145)
    if len(raw)>262144:raise ValueError("Input exceeds 256 KiB")
    return json.loads(raw)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,required=True)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("status");i=sub.add_parser("init");i.add_argument("--profile",required=True)
    sub.add_parser("recalibrate");a=sub.add_parser("promote");a.add_argument("--version",type=int,required=True);a.add_argument("--approve",required=True)
    sub.add_parser("monitor");sub.add_parser("rollback-preview");b=sub.add_parser("rollback");b.add_argument("--approve",required=True)
    r=sub.add_parser("run");r.add_argument("--task",choices=mw.TASKS,required=True);r.add_argument("--input",required=True)
    args=p.parse_args()
    try:
        # Validate baseline before creating durable state.
        profile=read(args.profile) if args.cmd=="init" else None
        if profile is not None:compared_profile(profile)
        with Memory(args.db,create=args.cmd=="init") as m:
            if args.cmd=="init":out={"active_version":m.initialize(profile)}
            elif args.cmd=="recalibrate":out=m.propose(mw.calibrate())
            elif args.cmd=="promote":out={"active_version":m.promote(args.version,args.approve)}
            elif args.cmd=="rollback-preview":out=m.rollback_preview()
            elif args.cmd=="rollback":out={"active_version":m.rollback(args.approve)}
            elif args.cmd=="monitor":out=m.monitor()
            elif args.cmd=="run":out=m.run(args.task,read(args.input))
            else:out=m.status()
        print(json.dumps(out,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,sqlite3.Error) as e:p.error(str(e))
if __name__=="__main__":main()

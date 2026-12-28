"""GEN III Alpha 1: deterministic, non-executing batch placement research."""
import argparse
import hashlib
import json
import math
import re
import sys
import time

MAX_AGE = 30
MAX_NODES = 4
MAX_JOBS = 16
MIB = 1024 * 1024

def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", value):
        raise ValueError("Invalid identifier.")
    return value

def integer(value, lower, upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError("Integer outside allowed bounds.")
    return value

def number(value, lower, upper):
    if type(value) not in (int, float) or not math.isfinite(value) or not lower <= value <= upper:
        raise ValueError("Number outside allowed bounds.")
    return value

def valid_node(n):
    keys = {"id","online","busy","observed_at","cpu_percent","total_mib","available_mib","capabilities"}
    if not isinstance(n, dict) or set(n) != keys:
        raise ValueError("Expected exact node fields.")
    identifier(n["id"])
    if type(n["online"]) is not bool or type(n["busy"]) is not bool:
        raise ValueError("Node online/busy must be boolean.")
    number(n["observed_at"], 0, 10**12)
    if n["cpu_percent"] is not None:
        number(n["cpu_percent"], 0, 100)
    total = integer(n["total_mib"], 1, 2**30)
    integer(n["available_mib"], 0, total)
    caps = n["capabilities"]
    if not isinstance(caps, list) or len(caps) > 2 or any(x not in ("cpu_trial","model_chat") for x in caps) or len(set(caps)) != len(caps):
        raise ValueError("Invalid declared node capabilities.")
    return dict(n)

def valid_job(j):
    if not isinstance(j, dict) or set(j) != {"id","kind","memory_mib","priority"}:
        raise ValueError("Expected exact job fields.")
    identifier(j["id"])
    if j["kind"] not in ("cpu_trial","model_chat"):
        raise ValueError("Unsupported planning workload.")
    integer(j["memory_mib"], 1, 2**20)
    integer(j["priority"], 1, 5)
    return dict(j)

def plan(nodes, jobs, now):
    number(now, 0, 10**12)
    if not isinstance(nodes,list) or not 1 <= len(nodes) <= MAX_NODES:
        raise ValueError("Supply 1–4 node snapshots.")
    if not isinstance(jobs,list) or not 1 <= len(jobs) <= MAX_JOBS:
        raise ValueError("Supply 1–16 job descriptors.")
    nodes = [valid_node(n) for n in nodes]
    jobs = [valid_job(j) for j in jobs]
    if len({n["id"] for n in nodes}) != len(nodes) or len({j["id"] for j in jobs}) != len(jobs):
        raise ValueError("Duplicate identifiers.")
    eligible, excluded = [], []
    for n in sorted(nodes,key=lambda n:n["id"]):
        age = now - n["observed_at"]
        reason = ("offline" if not n["online"] else "busy" if n["busy"] else
                  "stale_or_future" if not 0 <= age <= MAX_AGE else
                  "unknown_or_high_cpu" if n["cpu_percent"] is None or n["cpu_percent"] >= 90 else None)
        if reason:
            excluded.append({"id":n["id"],"reason":reason})
        else:
            # Reserve at least 1 GiB and 20% of total, matching GEN II's conservative policy.
            reserve = max(1024, (n["total_mib"]+4)//5)
            eligible.append((n,max(0,n["available_mib"]-reserve)))
    placements, deferred, used = [], [], set()
    for j in sorted(jobs,key=lambda j:(-j["priority"],j["id"])):
        candidates = [(n,free) for n,free in eligible if n["id"] not in used and
                      j["kind"] in n["capabilities"] and j["memory_mib"] <= free]
        if not candidates:
            deferred.append({"job":j["id"],"reason":"no_eligible_unused_node"})
            continue
        n,free = min(candidates,key=lambda x:(x[0]["cpu_percent"],x[1]-j["memory_mib"],x[0]["id"]))
        used.add(n["id"])
        placements.append({"job":j["id"],"node":n["id"],"kind":j["kind"],
                           "estimated_memory_mib":j["memory_mib"],"observed_cpu_percent":n["cpu_percent"],
                           "remaining_estimated_mib":free-j["memory_mib"]})
    result = {"schema":"quenne-hypercore-plan-v1","mode":"advisory_only",
              "planned_at":now,"placements":placements,"deferred":deferred,"excluded_nodes":excluded,
              "execution_authorized":False,"telemetry_authenticated_by_planner":False,
              "physical_acceleration_verified":False,"revalidate_before_dispatch":True}
    result["plan_sha256"] = hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,help="Local JSON file with node/job snapshots, no prompts or credentials.")
    args=p.parse_args(argv)
    try:
        with open(args.input,"rb") as f:raw=f.read(65537)
        if len(raw)>65536:raise ValueError("Input exceeds 64 KiB.")
        request=json.loads(raw)
        if not isinstance(request,dict) or set(request)!={"nodes","jobs"}:raise ValueError("Expected nodes and jobs.")
        print(json.dumps(plan(request["nodes"],request["jobs"],time.time()),indent=2,allow_nan=False))
    except (OSError,ValueError) as exc:p.error(str(exc))
    return 0

if __name__=="__main__":sys.exit(main())

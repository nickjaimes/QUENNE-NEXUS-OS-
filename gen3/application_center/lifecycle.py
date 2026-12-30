"""Read-only Linux telemetry, runtime lifecycle records and advisory routing."""
import argparse
import json
import math
import os
import platform
import shutil
import time
from pathlib import Path
from compatibility import assess_repo, SHA
from runtime import default_root, read_record
from sync import valid_name

WORKLOADS=("general","ai","graphics","quantum","optical","sensing")
def percent(used,total):
    if total<=0 or used<0 or used>total:raise ValueError("Invalid resource measurement")
    return round(100*used/total,2)

def cpu_snapshot(proc=Path("/proc")):
    fields=(proc/"stat").read_text().splitlines()[0].split()
    if fields[0]!="cpu" or len(fields)<9:raise ValueError("Host CPU statistics unavailable")
    values=list(map(int,fields[1:9]))
    if any(v<0 for v in values):raise ValueError("Invalid CPU counters")
    return sum(values),values[3]+values[4]

def cpu_usage(before,after):
    total=after[0]-before[0];idle=after[1]-before[1]
    return percent(total-idle,total)

def memory_snapshot(proc=Path("/proc")):
    vals={}
    for line in (proc/"meminfo").read_text().splitlines():
        k,_,v=line.partition(":")
        if k in ("MemTotal","MemAvailable"):vals[k]=int(v.split()[0])*1024
    total=vals["MemTotal"];available=vals["MemAvailable"]
    return {"totalBytes":total,"availableBytes":available,"usedPercent":percent(total-available,total)}

def disk_snapshot(path):
    path=Path(path)
    while not path.exists() and path!=path.parent:path=path.parent
    disk=shutil.disk_usage(path)
    return {"totalBytes":disk.total,"freeBytes":disk.free,"usedPercent":percent(disk.used,disk.total)}

def process_snapshot(pid, proc=Path("/proc"), uid=None):
    if type(pid) is not int or pid<=0:raise ValueError("Positive PID required")
    uid=os.getuid() if uid is None else uid
    p=proc/str(pid)
    info=(p/"status").read_text()
    found=[line.split()[1:] for line in info.splitlines() if line.startswith("Uid:")]
    if len(found)!=1 or not found[0] or any(int(x)!=uid for x in found[0]):raise PermissionError("Only same-user processes can be sampled")
    text=(p/"stat").read_text();end=text.rfind(")")
    if end<0 or text.split(" ",1)[0]!=str(pid):raise ValueError("Invalid process statistics")
    fields=text[end+1:].split()
    ticks=int(fields[11])+int(fields[12]);start=int(fields[19]);rss=int(fields[21])*os.sysconf("SC_PAGE_SIZE")
    if min(ticks,start,rss)<0:raise ValueError("Invalid process counters")
    return {"ticks":ticks,"start":start,"rssBytes":rss}

def process_usage(before,after,elapsed,clock_ticks=None):
    if before["start"]!=after["start"] or elapsed<=0 or after["ticks"]<before["ticks"]:raise ValueError("Process changed during sample")
    ticks=clock_ticks or os.sysconf("SC_CLK_TCK")
    return {"cpuPercentOneCore":round(100*(after["ticks"]-before["ticks"])/(ticks*elapsed),2),"rssBytes":after["rssBytes"]}

def recommend(cpu,memory,disk,workload):
    if workload not in WORKLOADS or any(not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or not 0<=v<=100 for v in (cpu,memory,disk)):
        raise ValueError("Valid percentages and workload required")
    pressure=[]
    if cpu>=85:pressure.append("High CPU utilization")
    if memory>=85:pressure.append("High memory utilization")
    if disk>=90:pressure.append("High storage utilization")
    action="Review limits and defer nonessential workloads" if pressure else "Use existing resource limits; benchmark before increasing concurrency"
    profile="Constrained" if pressure else "Headroom for benchmarking" if max(cpu,memory,disk)<60 else "Balanced"
    suggestions=[]
    if cpu>=85:suggestions.append("CPU: reduce discretionary concurrency.")
    if memory>=85:suggestions.append("Memory: postpone memory-heavy workloads.")
    if disk>=90:suggestions.append("Storage: defer new runtime creation; review old versions manually.")
    if not suggestions:suggestions.append("Keep current limits until a workload-specific benchmark is reviewed.")
    mapping={"general":"Binary / CPU baseline","ai":"Binary baseline; evaluate available GPU/NPU separately","graphics":"Binary baseline; evaluate verified GPU support","quantum":"Classical simulator only unless an external QPU is verified","optical":"Photonic model/simulation only unless hardware is verified","sensing":"Binary baseline; evaluate verified low-power accelerator"}
    return {"policy":"advisory-only","pressure":pressure,"action":action,"route":mapping[workload],"profile":profile,"suggestions":suggestions,"automaticChanges":False}

def sample(interval=.5,pid=None,workload="general",proc=Path("/proc"),disk_path=None):
    if platform.system()!="Linux":raise ValueError("Native telemetry requires Linux")
    if not isinstance(interval,(int,float)) or not math.isfinite(interval) or not .1<=interval<=5:raise ValueError("Interval must be 0.1 to 5 seconds")
    first=cpu_snapshot(proc);p1=None;process_error=None
    if pid is not None:
        try:p1=process_snapshot(pid,proc)
        except (OSError,ValueError,IndexError) as err:process_error=str(err)
    start=time.monotonic();time.sleep(interval);second=cpu_snapshot(proc);elapsed=time.monotonic()-start
    cpu=cpu_usage(first,second);mem=memory_snapshot(proc);disk=disk_snapshot(disk_path or default_root())
    process=None
    if p1 is not None:
        try:process={"pid":pid,**process_usage(p1,process_snapshot(pid,proc),elapsed)}
        except (OSError,ValueError,IndexError) as err:process_error=str(err)
    return {"schema":"quenne-resource-sample-v1","source":"linux-local","sampledAt":time.time(),"sampleWindowSeconds":round(elapsed,3),"cpuUsedPercent":cpu,"logicalCpuCount":os.cpu_count(),"memory":mem,"storage":disk,"process":process,"processError":process_error,"recommendation":recommend(cpu,mem["usedPercent"],disk["usedPercent"],workload)}

def runtime_report(name,root=None):
    if not valid_name(name):raise ValueError("Invalid repository name")
    root=Path(root or default_root());app=root/name.lower()
    if root.is_symlink() or app.is_symlink():raise ValueError("Unsafe runtime directory")
    if not app.exists():return {"schema":"quenne-runtime-lifecycle-v1","name":name.lower(),"selectedCommit":None,"versions":[]}
    if not app.is_dir():raise ValueError("Unsafe runtime directory")
    selected=None
    try:
        s=read_record(app/"selected.json")
        if s.get("name")==name.lower() and isinstance(s.get("commit"),str) and SHA.fullmatch(s["commit"]):selected=s["commit"]
    except (OSError,ValueError,AttributeError):pass
    rows=[]
    for p in sorted(app.iterdir()):
        if not SHA.fullmatch(p.name) or p.is_symlink() or not p.is_dir():continue
        health="incomplete"
        try:
            r=read_record(p/"record.json");env=p/"venv";cfg=env/"pyvenv.cfg"
            if r.get("name")==name.lower() and r.get("commit")==p.name and r.get("kind")=="empty-python-venv" and not env.is_symlink() and not cfg.is_symlink() and cfg.is_file():health="prepared"
        except (OSError,ValueError,AttributeError):pass
        rows.append({"commit":p.name,"state":("selected" if selected==p.name else "prepared") if health=="prepared" else "incomplete","recordHealth":health,"running":None})
    if not any(r["commit"]==selected and r["recordHealth"]=="prepared" for r in rows):selected=None
    return {"schema":"quenne-runtime-lifecycle-v1","name":name.lower(),"selectedCommit":selected,"versions":rows}

def update_report(name,root=None,assessor=assess_repo):
    lifecycle=runtime_report(name,root);selected=lifecycle["selectedCommit"];current=assessor(name)
    return {"schema":"quenne-update-review-v1","name":name.lower(),"selectedCommit":selected,"observedCommit":current["commit"],"status":"No selected version" if selected is None else "Same commit" if selected==current["commit"] else "Different commit; review required","approved":False,"installed":False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);subs=parser.add_subparsers(dest="action",required=True)
    p=subs.add_parser("sample");p.add_argument("--seconds",type=float,default=.5);p.add_argument("--pid",type=int);p.add_argument("--workload",choices=WORKLOADS,default="general")
    subs.add_parser("runtimes").add_argument("name");subs.add_parser("updates").add_argument("name")
    a=parser.parse_args(argv)
    try:
        if a.action=="sample":r=sample(a.seconds,a.pid,a.workload)
        elif a.action=="runtimes":r=runtime_report(a.name)
        else:r=update_report(a.name)
        print(json.dumps(r,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError) as err:parser.exit(2,"Measurement unavailable: "+str(err)+"\n")
if __name__=="__main__":raise SystemExit(main())

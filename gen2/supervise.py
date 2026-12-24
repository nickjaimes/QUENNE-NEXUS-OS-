#!/usr/bin/env python3
"""Opt-in bounded restart supervisor for the fixed local NEXUS coordinator."""
import argparse
from pathlib import Path
import signal
import subprocess
import sys
import threading

def supervise(server_args,restarts=3,stop=None):
    """Restart only a failed process; never replay jobs. Fresh token each launch."""
    stop=stop or threading.Event()
    if type(restarts) is not int or not 0<=restarts<=3 or "--volatile" in server_args:
        raise ValueError("Durable journal required; at most three restarts.")
    script=Path(__file__).resolve().with_name("server.py")
    for attempt in range(restarts+1):
        if stop.is_set():return 0
        proc=subprocess.Popen([sys.executable,str(script),*server_args],start_new_session=True)
        print(f"NEXUS supervisor: coordinator PID {proc.pid}, launch {attempt+1}/{restarts+1}",flush=True)
        try:
            while not stop.is_set():
                try:code=proc.wait(timeout=.2);break
                except subprocess.TimeoutExpired:continue
            else:return 0
        finally:
            if proc.poll() is None:
                try:proc.send_signal(signal.SIGINT);proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    try:proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
        if stop.is_set() or code==0:return 0
        if attempt==restarts:
            print("NEXUS supervisor: restart budget exhausted; investigate manually.",flush=True)
            return 1
        print("NEXUS supervisor: coordinator failed; restart follows after backoff. No replay.",flush=True)
        if stop.wait(2**attempt):return 0
    return 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8766);p.add_argument("--state-dir",required=True)
    p.add_argument("--allow-model",action="append",default=[]);p.add_argument("--model-profiles")
    p.add_argument("--mesh-config");p.add_argument("--restarts",type=int,default=3,choices=range(4))
    a=p.parse_args()
    args=["--port",str(a.port),"--state-dir",a.state_dir]
    for model in a.allow_model:args+=["--allow-model",model]
    if a.model_profiles:args+=["--model-profiles",a.model_profiles]
    if a.mesh_config:args+=["--mesh-config",a.mesh_config]
    stop=threading.Event()
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *_:stop.set())
    raise SystemExit(supervise(args,a.restarts,stop))
if __name__=="__main__":main()

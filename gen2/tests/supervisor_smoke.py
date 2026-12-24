"""Real coordinator failure/restart test using only a temporary state and loopback."""
import json
import os
from pathlib import Path
import queue
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from mesh_process_smoke import api,port
ROOT=Path(__file__).resolve().parents[1]
def main():
    with tempfile.TemporaryDirectory() as state:
        p=port()
        supervisor=subprocess.Popen([sys.executable,str(ROOT/"supervise.py"),"--state-dir",state,"--port",str(p),"--restarts","1"],
                                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        lines=queue.Queue()
        def read():
            for line in supervisor.stdout:lines.put(line)
        threading.Thread(target=read,daemon=True).start()
        def launch():
            pid=token=None;deadline=time.monotonic()+10
            while time.monotonic()<deadline and (pid is None or token is None):
                try:line=lines.get(timeout=.5)
                except queue.Empty:continue
                match=re.search(r"coordinator PID (\d+)",line)
                if match:pid=int(match.group(1))
                if line.startswith("Local session token: "):token=line.split(": ",1)[1].strip()
            if pid is None or token is None:raise RuntimeError("Coordinator did not launch.")
            return pid,token
        try:
            pid,token=launch()
            j=api(p,token,"/api/v2/jobs",{"operation":"sample_telemetry","parameters":{}})
            assert j["state"]=="PROPOSED"
            # Kill only the child launched by this test.
            os.kill(pid,signal.SIGKILL)
            pid2,token2=launch()
            assert pid2!=pid and token2!=token
            assert api(p,token2,"/api/v2/health")["recovered_interrupted"]==1
            assert api(p,token2,"/api/v2/checkpoints")["checkpoints"][0]["state"]=="INTERRUPTED"
            assert api(p,token2,"/api/v2/jobs")["jobs"]==[]
            assert api(p,token2,"/api/v2/watchdog")["automatic_host_actions"] is False
            print("Supervised restart passed: fresh token, durable interruption, no replay.")
        finally:
            if supervisor.poll() is None:supervisor.terminate()
            try:supervisor.wait(timeout=7)
            except subprocess.TimeoutExpired:supervisor.kill();supervisor.wait()
if __name__=="__main__":main()

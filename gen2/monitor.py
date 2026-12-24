"""Bounded, read-only health trend monitor; no automatic host mutations."""
from collections import deque
import math
import threading
import time

def percentage(value):
    return value if type(value) in (int,float) and math.isfinite(value) and 0<=value<=100 else None

class HealthMonitor:
    def __init__(self,telemetry,engine,interval=2.0,clock=time.monotonic,autostart=True):
        self.telemetry=telemetry;self.engine=engine;self.interval=interval;self.clock=clock
        self.history=deque(maxlen=60);self.lock=threading.Lock();self.stop=threading.Event()
        self.thread=None
        if autostart:
            self.thread=threading.Thread(target=self._loop,daemon=True,name="nexus-health-monitor")
            self.thread.start()
    def collect(self):
        try:
            s=self.telemetry.sample()
            entry={"time":self.clock(),"cpu_percent":percentage(s.get("cpu_percent")),
                   "memory_percent":percentage(s.get("memory",{}).get("used_percent")),
                   "disk_percent":percentage(s.get("disk",{}).get("used_percent")),"sample_error":False}
        except Exception:
            entry={"time":self.clock(),"cpu_percent":None,"memory_percent":None,"disk_percent":None,"sample_error":True}
        with self.lock:self.history.append(entry)
    def _loop(self):
        while not self.stop.is_set():
            self.collect()
            if self.stop.wait(self.interval):break
    def status(self):
        with self.lock:history=list(self.history)
        h=self.engine.health()
        alerts=[]
        if not h["worker_alive"]:alerts.append({"code":"worker_stopped","severity":"critical","recommendation":"Investigate coordinator; restart through the supervised service."})
        if h["storage_fault"]:alerts.append({"code":"journal_fault","severity":"critical","recommendation":"Admission blocked; investigate state directory and restart manually."})
        if h["model_cooldown_seconds"]>0:alerts.append({"code":"model_cooldown","severity":"warning","recommendation":"Wait for cooldown; submit a fresh approved request after checking backend."})
        if len(history)>=3 and all(x["sample_error"] for x in history[-3:]):
            alerts.append({"code":"sample_failure","severity":"warning","recommendation":"Telemetry unavailable; inspect local read permissions."})
        forecasts={}
        for metric,threshold in (("cpu_percent",85),("memory_percent",85),("disk_percent",90)):
            tail=history[-3:]
            if len(tail)==3 and all(x[metric] is not None and x[metric]>=threshold for x in tail):
                alerts.append({"code":metric+"_sustained","severity":"warning","recommendation":"Review workloads and available capacity; no automatic host changes."})
            recent=history[-4:]
            if len(recent)!=4 or any(x[metric] is None for x in recent):continue
            elapsed=recent[-1]["time"]-recent[0]["time"]
            if not 0<elapsed<=60:continue
            if not all(recent[i][metric]>=recent[i-1][metric] for i in range(1,4)):continue
            slope=(recent[-1][metric]-recent[0][metric])/elapsed
            projected=max(0,min(100,recent[-1][metric]+30*slope))
            forecasts[metric]={"projected_30s_percent":round(projected,1),"slope_per_second":round(slope,3)}
            if slope>0 and recent[-1][metric]<threshold<=projected:
                alerts.append({"code":metric+"_trend","severity":"advisory","recommendation":"Rising trend could cross pressure threshold; review before proposing work."})
        return {"sample_count":len(history),"latest":history[-1] if history else None,"forecasts":forecasts,
                "alerts":alerts,"method":"four-sample linear trend heuristic, not calibrated failure prediction",
                "monitor_alive":self.thread.is_alive() if self.thread else False,"automatic_host_actions":False}
    def close(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=2)

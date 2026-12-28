"""Read-only Linux capability hints and observed package-energy counter deltas."""
import os
import re
import threading
import time
from pathlib import Path

class Hardware:
    def __init__(self,sys_root="/sys",clock=time.monotonic):
        self.root=Path(sys_root);self.clock=clock;self.previous=None;self.lock=threading.Lock()
    def sample(self):
        with self.lock:
            devices=[]
            for p in sorted((self.root/"bus/pci/devices").glob("*"))[:512]:
                try:
                    code=(p/"class").read_text().strip().lower()
                    if not re.fullmatch(r"0x[0-9a-f]{6}",code) or code[2:4] not in ("03","12"):continue
                    vendor=(p/"vendor").read_text().strip().lower()
                    device=(p/"device").read_text().strip().lower()
                    if not all(re.fullmatch(r"0x[0-9a-f]{4}",x) for x in (vendor,device)):continue
                    devices.append({"kind":"display_candidate" if code[2:4]=="03" else "accelerator_candidate","vendor":vendor,"device":device})
                    if len(devices)>=32:break
                except (OSError,ValueError):continue
            # Kernel-exposed class entries are hints, never proof of a working device/driver.
            kernel_candidates = {}
            for kind, directory, pattern in (
                ("drm_card", "class/drm", r"card[0-9]+"),
                ("drm_render", "class/drm", r"renderD[0-9]+"),
                ("compute_accelerator", "class/accel", r"accel[0-9]+"),
            ):
                kernel_candidates[kind] = [
                    x.name for x in sorted((self.root/directory).glob("*"))
                    if re.fullmatch(pattern, x.name) and x.exists()
                ][:32]
            counters={}
            for p in sorted((self.root/"class/powercap").glob("*"))[:128]:
                if not re.fullmatch(r"(?:intel|amd)-rapl:[0-9]+",p.name):continue
                try:
                    label=(p/"name").read_text().strip().lower()
                    if not label.startswith("package-"):continue
                    value=int((p/"energy_uj").read_text())
                    if value>=0:counters[p.name]=value
                except (OSError,ValueError):continue
            now=self.clock();watts=None
            if self.previous is not None and counters:
                stamp,old=self.previous;elapsed=now-stamp
                if .1<=elapsed<=60 and counters.keys()==old.keys() and all(counters[k]>=old[k] for k in counters):
                    watts=round(sum(counters[k]-old[k] for k in counters)/1e6/elapsed,3)
            self.previous=(now,counters) if counters else None
            return {"logical_cpus":os.cpu_count(),"pci_candidates":devices,"package_power_w":watts,
                    "kernel_device_candidates":kernel_candidates,
                    "power_scope":"readable_cpu_package_counters_only","accelerator_execution_verified":False}

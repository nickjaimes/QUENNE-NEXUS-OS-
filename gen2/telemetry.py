"""Read-only Linux telemetry; absent values remain None. No external commands."""
import os
import platform
import shutil
import threading
import time
from pathlib import Path

class Telemetry:
    def __init__(self, proc="/proc", sys="/sys", disk="/"):
        self.proc, self.sys, self.disk = Path(proc), Path(sys), disk
        self.previous = None
        self.lock = threading.Lock()

    def _cpu(self):
        try:
            fields = (self.proc / "stat").read_text().splitlines()[0].split()
            if fields[0] != "cpu":
                return None
            v = list(map(int, fields[1:9]))
            if len(v) < 4:
                return None
            total, idle = sum(v), v[3] + (v[4] if len(v) > 4 else 0)
            prev = self.previous
            self.previous = (total, idle)
            if prev is None or total <= prev[0]:
                return None
            busy = 1 - (idle - prev[1]) / (total - prev[0])
            return round(max(0, min(100, busy * 100)), 2)
        except (OSError, ValueError, IndexError):
            return None

    def _memory(self):
        try:
            data = {}
            for line in (self.proc / "meminfo").read_text().splitlines():
                k, v = line.split(":", 1)
                data[k] = int(v.strip().split()[0]) * 1024
            total = data["MemTotal"]
            avail = data.get("MemAvailable")
            if total <= 0 or avail is None or not 0 <= avail <= total:
                return {"total_bytes": total, "available_bytes": None, "used_percent": None}
            return {"total_bytes": total, "available_bytes": avail,
                    "used_percent": round((total-avail)/total*100, 2)}
        except (OSError, ValueError, IndexError, KeyError):
            return {"total_bytes": None, "available_bytes": None, "used_percent": None}

    def _disk(self):
        try:
            d = shutil.disk_usage(self.disk)
            return {"total_bytes": d.total, "free_bytes": d.free,
                    "used_percent": round(d.used / d.total * 100, 2) if d.total else None}
        except (OSError, ValueError):
            return {"total_bytes": None, "free_bytes": None, "used_percent": None}

    def _processes(self):
        try:
            return sum(p.name.isdecimal() for p in self.proc.iterdir())
        except OSError:
            return None

    def _temperatures(self):
        values = []
        try:
            for p in sorted((self.sys / "class/thermal").glob("thermal_zone*"))[:64]:
                try:
                    temp = float((p / "temp").read_text()) / 1000
                    name = (p / "type").read_text().strip()[:80]
                    if -100 <= temp <= 200:
                        values.append({"sensor": name, "celsius": round(temp, 2)})
                except (ValueError, OSError):
                    continue
        except OSError:
            pass
        return values

    def sample(self):
        with self.lock:
            try: load = list(os.getloadavg())
            except (AttributeError, OSError): load = None
            try: uptime = float((self.proc / "uptime").read_text().split()[0])
            except (OSError, ValueError, IndexError): uptime = None
            return {"schema_version": 1, "execution_mode": "measured_local", "observed_at": time.time(),
                    "platform": platform.system()+" "+platform.release(), "architecture": platform.machine(),
                    "logical_cpus": os.cpu_count(), "cpu_percent": self._cpu(), "memory": self._memory(),
                    "disk": self._disk(), "process_count": self._processes(), "load_average": load,
                    "uptime_seconds": uptime, "temperatures": self._temperatures()}

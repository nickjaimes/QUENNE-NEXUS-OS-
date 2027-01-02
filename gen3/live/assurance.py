"""Phase IX: limited read-only Linux inventory and digest-bound QEMU receipts."""
import argparse
import datetime
import hashlib
import json
import os
import platform
import re
from pathlib import Path
from smoke import smoke, observed
from boot_contract import VERSION

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def read(path):
    try:
        with Path(path).open("r", errors="replace") as f:
            return f.read(4096).strip()
    except OSError:
        return None

def entries(path):
    try:
        return sorted(Path(path).iterdir())
    except OSError:
        return None

def inventory(sysroot=Path("/sys"), procroot=Path("/proc")):
    sysroot, procroot = Path(sysroot), Path(procroot)
    mem = re.search(r"(?m)^MemTotal:\s+(\d+)\s+kB$", read(procroot/"meminfo") or "")
    arch = platform.machine()
    cpu = os.cpu_count()
    pci = entries(sysroot/"bus/pci/devices")
    classes = {}
    if pci is not None:
        for dev in pci[:1024]:
            raw = read(dev/"class") or ""
            key = raw[2:4].lower() if re.fullmatch(r"0x[0-9a-fA-F]{6}",raw) else "unknown"
            cls = classes.setdefault(key, {"observed":0,"driver_bound":0})
            cls["observed"] += 1
            if (dev/"driver").is_symlink() and (dev/"driver").exists():
                cls["driver_bound"] += 1
    efivis = (sysroot/"firmware/efi").is_dir()
    secure = "unknown"
    if efivis:
        variables = entries(sysroot/"firmware/efi/efivars") or []
        for v in variables:
            if v.name.lower()=="secureboot-8be4df61-93ca-11d2-aa0d-00e098032b8c":
                try:
                    with v.open("rb") as f: data=f.read(6)
                    if len(data)==5 and data[4] in (0,1):
                        secure="enabled" if data[4] else "disabled"
                except OSError: pass
    return {"schema":"quenne-hardware-observation-v1","version":VERSION,"observed_at":now(),
            "architecture":arch,"kernel":platform.release(),"logical_cpus":cpu,
            "memory_kib":int(mem.group(1)) if mem else None,
            "uefi_visible":efivis,"secure_boot_setting":secure,
            "pci_classes":classes if pci is not None else None,
            "pci_truncated":pci is not None and len(pci)>1024,
            "scope":"kernel-visible observation only; VM/container restrictions possible",
            "compatibility_certified":False}

def receipt(iso, firmware, log, timeout):
    iso,log=Path(iso),Path(log)
    before=digest(iso)
    started=now()
    error=None
    try: code=smoke(iso,firmware,timeout,log)
    except (OSError,ValueError) as exc:
        code=None; error=type(exc).__name__
    after=digest(iso)
    seen=observed(log,firmware)
    outcome=("candidate-user-space-marker" if code==0 and seen and before==after
             else "blocked" if code is None else "not-verified")
    return {"schema":"quenne-boot-receipt-v1","version":VERSION,"started_at":started,
            "finished_at":now(),"firmware":firmware,"iso_sha256":before,
            "iso_unchanged":before==after,"serial_sha256":digest(log) if log.is_file() else None,
            "serial_bytes":log.stat().st_size if log.is_file() else 0,
            "marker_observed":seen,"exit_code":code,"error":error,"outcome":outcome,
            "scope":"diskless QEMU optical boot, no network; marker not physical or graphical certification",
            "physical_certified":False,"signed":False}

def write_report(path,report):
    with Path(path).open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2);f.write("\n")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    probe=sub.add_parser("probe");probe.add_argument("--output",required=True,type=Path)
    boot=sub.add_parser("boot");boot.add_argument("iso",type=Path)
    boot.add_argument("--firmware",required=True,choices=("bios","uefi"))
    boot.add_argument("--log",required=True,type=Path);boot.add_argument("--output",required=True,type=Path)
    boot.add_argument("--timeout",type=int,default=600)
    a=p.parse_args()
    if a.output.exists(): p.error("Use a fresh output path")
    if a.action=="probe":
        if platform.system()!="Linux": p.error("Linux required")
        write_report(a.output,inventory());return 0
    if a.log.exists() or a.log.resolve()==a.output.resolve(): p.error("Use distinct fresh log and output paths")
    if not 30<=a.timeout<=1200: p.error("Timeout must be 30–1200 seconds")
    result=receipt(a.iso,a.firmware,a.log,a.timeout)
    write_report(a.output,result)
    return 0 if result["outcome"]=="candidate-user-space-marker" else 1

if __name__=="__main__":
    raise SystemExit(main())

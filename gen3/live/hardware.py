"""Read-only local hardware inventory; does not certify support or touch disks."""
import json
import os
import platform
from pathlib import Path
def inventory(sysroot=Path("/sys"),procroot=Path("/proc")):
    def safe_read(path):
        try:return path.read_text(errors="replace")[:16384]
        except OSError:return ""
    mem=next((line.split()[1] for line in safe_read(procroot/"meminfo").splitlines() if line.startswith("MemTotal:")),None)
    try:pci=sorted(p.name for p in (sysroot/"bus/pci/devices").iterdir())[:256]
    except OSError:pci=[]
    try:blocks=sorted(p.name for p in (sysroot/"block").iterdir())[:256]
    except OSError:blocks=[]
    return {"architecture":platform.machine(),"kernel":platform.release(),"logical_cpus":os.cpu_count(),"memory_kib":int(mem) if mem and mem.isdigit() else None,"uefi_visible":(sysroot/"firmware/efi").is_dir(),"pci_device_addresses":pci,"block_device_names":blocks,"scope":"read-only observation; not a hardware compatibility guarantee"}
if __name__=="__main__":print(json.dumps(inventory(),indent=2))

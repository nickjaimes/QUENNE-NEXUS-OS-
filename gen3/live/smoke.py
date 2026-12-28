"""Diskless QEMU smoke test for the live user-space boot marker (BIOS or UEFI)."""
import argparse
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

MARKER=b"QUENNE_LIVE_BOOT_OK v0.3.0-beta.6"
def command(iso,log,firmware,variables=None):
    args=["qemu-system-x86_64","-machine","accel=tcg","-m","4096","-smp","2","-display","none","-serial","file:"+str(log),"-monitor","none","-nic","none","-no-reboot","-boot","d","-cdrom",str(iso)]
    if firmware=="uefi":
        if variables is None: raise ValueError("UEFI requires a disposable OVMF variables file")
        args += ["-drive","if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd","-drive","if=pflash,format=raw,file="+str(variables)]
    elif firmware!="bios": raise ValueError("Unknown firmware mode")
    return args

def smoke(iso,firmware,timeout,log):
    iso,log=Path(iso).resolve(),Path(log).resolve()
    if not iso.is_file(): raise FileNotFoundError(iso)
    if log.exists(): raise FileExistsError("Use a fresh log path")
    with tempfile.TemporaryDirectory() as temp:
        var=None
        if firmware=="uefi":
            var=Path(temp)/"OVMF_VARS.fd"
            shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd",var)
        proc=subprocess.Popen(command(iso,log,firmware,var),stdin=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+timeout
            while time.monotonic()<deadline:
                if log.exists() and MARKER in log.read_bytes():
                    print(f"{firmware}: live user-space marker observed")
                    return 0
                if proc.poll() is not None: break
                time.sleep(2)
            print(f"{firmware}: live boot marker not observed; inspect {log}")
            return 1
        finally:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired: proc.kill();proc.wait()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("iso",type=Path);p.add_argument("--firmware",choices=("bios","uefi"),required=True)
    p.add_argument("--log",type=Path,required=True);p.add_argument("--timeout",type=int,default=600)
    a=p.parse_args()
    if not 30<=a.timeout<=1200:p.error("timeout must be 30–1200 seconds")
    raise SystemExit(smoke(a.iso,a.firmware,a.timeout,a.log))

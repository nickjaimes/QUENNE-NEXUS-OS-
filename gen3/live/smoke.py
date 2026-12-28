"""Diskless QEMU firmware-specific smoke test with serial and screen evidence."""
import argparse
import json
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

VERSION="0.3.0-beta.6.1"
def marker(firmware):
    return f"QUENNE_LIVE_BOOT_OK {VERSION} firmware={firmware}".encode()

def observed(log,firmware):
    return log.is_file() and marker(firmware) in [line.strip() for line in log.read_bytes().splitlines()]

def command(iso,log,firmware,variables=None,qmp=None):
    args=["qemu-system-x86_64","-machine","accel=tcg","-m","4096","-smp","2","-display","none","-serial","file:"+str(log),"-monitor","none","-nic","none","-no-reboot","-boot","d","-cdrom",str(iso)]
    if qmp: args += ["-qmp","unix:"+str(qmp)+",server=on,wait=off"]
    if firmware=="uefi":
        if variables is None: raise ValueError("UEFI requires a disposable OVMF variables file")
        args += ["-drive","if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd","-drive","if=pflash,format=raw,file="+str(variables)]
    elif firmware!="bios": raise ValueError("Unknown firmware mode")
    return args

def screenshot(qmp,output):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
            conn.settimeout(4);conn.connect(str(qmp))
            f=conn.makefile("rwb")
            def receive():
                while True:
                    line=f.readline()
                    if not line: raise OSError("QMP disconnected")
                    obj=json.loads(line)
                    if "event" not in obj:return obj
            receive()
            for request in ({"execute":"qmp_capabilities"},{"execute":"screendump","arguments":{"filename":str(output)}}):
                f.write(json.dumps(request).encode()+b"\n");f.flush()
                response=receive()
                if "error" in response: raise OSError(str(response["error"]))
    except (OSError,ValueError) as exc:
        print("QMP screen capture unavailable:",exc)

def smoke(iso,firmware,timeout,log):
    iso,log=Path(iso).resolve(),Path(log).resolve()
    if not iso.is_file(): raise FileNotFoundError(iso)
    if log.exists(): raise FileExistsError("Use a fresh log path")
    with tempfile.TemporaryDirectory() as temp:
        var=None;qmp=Path(temp)/"qmp.sock"
        if firmware=="uefi":
            var=Path(temp)/"OVMF_VARS.fd"
            shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd",var)
        proc=subprocess.Popen(command(iso,log,firmware,var,qmp),stdin=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+timeout
            started=time.monotonic();next_capture=30
            while time.monotonic()<deadline:
                if observed(log,firmware):
                    print(f"{firmware}: firmware-specific live user-space marker observed")
                    screenshot(qmp,log.with_suffix(".pass.ppm"))
                    return 0
                if proc.poll() is not None: break
                elapsed=time.monotonic()-started
                if elapsed>=next_capture:
                    screenshot(qmp,log.with_suffix(f".{next_capture}s.ppm"))
                    next_capture+=120
                time.sleep(2)
            screenshot(qmp,log.with_suffix(".failure.ppm"))
            print(f"{firmware}: marker not observed; serial bytes={log.stat().st_size if log.exists() else 0}")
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

"""Observe the exact Phase IX candidate in a diskless network-disabled QEMU guest.

Screenshots are evidence for human inspection, not automatic GUI pass decisions.
No host data disk or remote command interface is exposed.
"""
import argparse
import hashlib
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LIVE = Path(__file__).resolve().parents[1]/"live"
sys.path.insert(0,str(LIVE))
from smoke import command, observed

EXPECTED="2d7c239046a0abac3f376b141afd9b7e038c28e884601aec861e2341c99ed3ce"

def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def rpc(socketpath, execute, arguments=None):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
        conn.settimeout(10);conn.connect(str(socketpath))
        with conn.makefile("rwb") as f:
            def receive():
                while True:
                    line=f.readline()
                    if not line:raise OSError("QMP disconnected")
                    obj=json.loads(line)
                    if "event" not in obj:return obj
            receive()
            for name,args in [("qmp_capabilities",None),(execute,arguments)]:
                req={"execute":name}
                if args is not None:req["arguments"]=args
                f.write(json.dumps(req).encode()+b"\n");f.flush()
                result=receive()
                if "error" in result:raise OSError(str(result["error"]))
            return result

def send(qmp,keys):
    rpc(qmp,"send-key",{"keys":[{"type":"qcode","data":x} for x in keys],"hold-time":80})
    time.sleep(.15)

def launch(qmp,app):
    if app not in ("quenne-desktop","quenne-applications"):raise ValueError("fixed launcher only")
    send(qmp,["alt","f2"]);time.sleep(2)
    for ch in app:send(qmp,["minus" if ch=="-" else ch])
    time.sleep(.5);send(qmp,["ret"])

def capture(qmp,out):
    rpc(qmp,"screendump",{"filename":str(out)})
    if not out.is_file() or out.stat().st_size==0:raise OSError("Empty screenshot")
    return {"file":out.name,"sha256":digest(out)}

def run(iso,out):
    iso,out=Path(iso).resolve(),Path(out).resolve()
    if digest(iso)!=EXPECTED:raise ValueError("Candidate SHA-256 mismatch")
    out.mkdir(exist_ok=False)
    report={"schema":"quenne-guest-display-evidence-v1","iso_sha256":EXPECTED,"firmware":"uefi",
            "scope":"diskless no-network QEMU; screenshots require human review",
            "boot_marker":False,"captures":[],"graphical_certified":False,"physical_certified":False}
    log=out/"uefi-guest.log"
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);qmp=root/"qmp.sock";var=root/"OVMF_VARS.fd"
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd",var)
        proc=subprocess.Popen(command(iso,log,"uefi",var,qmp),stdin=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+600
            while time.monotonic()<deadline:
                if observed(log,"uefi"):
                    report["boot_marker"]=True;break
                if proc.poll() is not None:break
                time.sleep(2)
            if not report["boot_marker"]:raise RuntimeError("Expected UEFI boot marker not observed")
            time.sleep(55)
            report["captures"].append(capture(qmp,out/"desktop-before.ppm"))
            launch(qmp,"quenne-desktop");time.sleep(25)
            report["captures"].append(capture(qmp,out/"desktop-launch.ppm"))
            launch(qmp,"quenne-applications");time.sleep(25)
            report["captures"].append(capture(qmp,out/"application-center-launch.ppm"))
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
            report["iso_unchanged"]=digest(iso)==EXPECTED
            (out/"guest-display-report.json").write_text(json.dumps(report,indent=2)+"\n")
    if not report["iso_unchanged"]:raise RuntimeError("ISO digest changed")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("iso",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();run(a.iso,a.output)

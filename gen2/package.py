#!/usr/bin/env python3
"""Deterministic source package; no installation, boot image, or signing keys."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile

VERSION="0.2.0-beta.4"
FILES=("README.md","BETA1-DEPLOYMENT.md","BETA2-HETEROGENEOUS.md","BETA3-RESILIENCE.md","BETA4-VALIDATION.md",
       "cpu_worker.py","engine.py","hardware.py","mesh.py","mesh_node.py","planner.py","release.py",
       "research.py","quadra.py","resilience.py","server.py","telemetry.py","monitor.py","supervise.py","package.py","validate_target.py",
       "web/index.html","web/app.js","web/style.css")
def build(root,output):
    root=Path(root);output=Path(output)
    data={}
    for rel in FILES:
        p=root/rel
        if p.is_symlink() or not p.is_file() or p.stat().st_size>1024**2:raise ValueError("Missing or invalid allowlisted source: "+rel)
        data["gen2/"+rel]=p.read_bytes()
    manifest={"release":VERSION,"files":[{"path":k,"size":len(v),"sha256":hashlib.sha256(v).hexdigest()} for k,v in sorted(data.items())]}
    data["manifest.json"]=json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()+b"\n"
    with output.open("xb") as raw:
        with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0,compresslevel=9) as gz:
            with tarfile.open(fileobj=gz,mode="w",format=tarfile.USTAR_FORMAT) as tar:
                for name,content in sorted(data.items()):
                    info=tarfile.TarInfo(name);info.size=len(content);info.mtime=0
                    info.uid=info.gid=0;info.uname=info.gname="";info.mode=0o644
                    tar.addfile(info,io.BytesIO(content))
    return hashlib.sha256(output.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",required=True)
    a=p.parse_args()
    try:print(build(Path(__file__).resolve().parent,a.output)+"  "+a.output)
    except (OSError,ValueError) as e:p.error(str(e))
if __name__=="__main__":main()

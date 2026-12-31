"""Build only the fixed, harmless QUENNE packaging fixture. Never install it."""
import json
import os
import subprocess
import tempfile
from pathlib import Path
import sys
from distribution import make_bundle,identity,verify_bundle,exclusive,digest

PROBE=b"""#!/usr/bin/python3
import hashlib
import json
assert hashlib.sha256(b"abc").hexdigest() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
assert sum(range(101)) == 5050
print(json.dumps({"probe":"quenne-packaging-fixture-v1","result":"pass"}))
"""
CONTROL="""Package: quenne-nexus-probe
Version: 1.0.0
Section: utils
Priority: optional
Architecture: all
Depends: python3
Maintainer: QUENNE Research Institute
Description: Fixed demonstration probe for the QUENNE packaging pipeline
 Not a complete application or operating-system package.
"""
EPOCH=1767225600

def build_deb(out):
    out=Path(out)
    if out.exists():raise ValueError("Fixture output exists")
    with tempfile.TemporaryDirectory(prefix="quenne-deb-") as folder:
        stage=Path(folder)/"stage";control=stage/"DEBIAN";binpath=stage/"usr/bin";control.mkdir(parents=True);binpath.mkdir(parents=True)
        (control/"control").write_text(CONTROL,encoding="utf-8");(binpath/"quenne-nexus-probe").write_bytes(PROBE)
        (control/"control").chmod(0o644);(binpath/"quenne-nexus-probe").chmod(0o755)
        for p in [stage,*stage.rglob("*")]:os.utime(p,(EPOCH,EPOCH));p.chmod(0o755) if p.is_dir() else None
        env={**os.environ,"SOURCE_DATE_EPOCH":str(EPOCH)}
        subprocess.run(["/usr/bin/dpkg-deb","--root-owner-group","-Zgzip","--build",str(stage),str(out)],env=env,check=True,capture_output=True,timeout=30)
        # Extract ONLY this known self-built fixture into a new temporary folder.
        extracted=Path(folder)/"extracted";subprocess.run(["/usr/bin/dpkg-deb","-x",str(out),str(extracted)],check=True,capture_output=True,timeout=10)
        script=extracted/"usr/bin/quenne-nexus-probe"
        if script.read_bytes()!=PROBE:raise ValueError("Extracted fixed probe differs")
        run=subprocess.run([sys.executable,"-I","-S",str(script)],cwd=folder,env={},capture_output=True,text=True,check=True,timeout=10)
        if json.loads(run.stdout)!={"probe":"quenne-packaging-fixture-v1","result":"pass"}:raise ValueError("Fixture execution mismatch")
    return {"artifact":out.name,"sha256":digest(out.read_bytes()),"fixtureExecution":"pass","installed":False}

def main(folder):
    folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=True)
    deb=folder/"quenne-nexus-probe_1.0.0_all.deb";result=build_deb(deb)
    archive_name="quenne-nexus-probe-1.0.0.zip"
    archive,desc=make_bundle(identity("quenne-nexus-probe","1.0.0",fixture=True),[deb],archive_name)
    exclusive(folder/archive_name,archive);exclusive(folder/"quenne-nexus-probe-1.0.0.release.json",desc)
    result["bundleVerification"]=verify_bundle(archive,desc)
    exclusive(folder/"development-package-evidence.json",(json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps(result,indent=2))
if __name__=="__main__":main(sys.argv[1])

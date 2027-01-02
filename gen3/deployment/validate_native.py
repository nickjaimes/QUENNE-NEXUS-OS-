"""Stage and exercise QUENNE's real Linux user-space entry points, never boot or install."""
import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCHEMA = "quenne-native-deployment-validation-v1"

def run(args, cwd, env, timeout=20):
    p = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"Unexpected process exit {p.returncode}")
    return p.stdout

def check(condition, message):
    if not condition:
        raise ValueError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def gui_window(script, expected, cwd, env):
    # Uses a real display (CI provides dedicated Xvfb), not a Tk mock.
    with tempfile.TemporaryFile(mode="w+b") as out:
        p = subprocess.Popen([sys.executable,str(script)],cwd=cwd,env=env,stdout=out,stderr=out)
        try:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if p.poll() is not None:
                    raise RuntimeError("Native graphical process exited before a visible window")
                tree=run(["xwininfo","-root","-tree"],cwd,env,timeout=5)
                for line in tree.splitlines():
                    if expected in line:
                        match=re.search(r"\b0x[0-9a-f]+\b",line)
                        if match and "Map State: IsViewable" in run(["xwininfo","-id",match.group()],cwd,env,timeout=5):
                            return "Real application window mapped on dedicated X display"
                time.sleep(.3)
            raise RuntimeError("Expected mapped GUI window not observed")
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill();p.wait()

def validate(source, commit, gui=False):
    source=Path(source).resolve()
    if platform.system()!="Linux" or not re.fullmatch(r"[0-9a-f]{40}",commit):
        raise ValueError("Linux and full source commit required")
    results=[]
    def attempt(name,fn):
        try:
            note=fn()
            results.append({"check":name,"status":"pass","detail":str(note)})
        except (OSError,ValueError,RuntimeError,KeyError,TypeError,subprocess.SubprocessError) as exc:
            results.append({"check":name,"status":"fail","detail":f"{type(exc).__name__}: {str(exc)[:150]}"})
    def skip(name,why):
        results.append({"check":name,"status":"not-run","detail":why})
    with tempfile.TemporaryDirectory(prefix="quenne-native-validation-") as tmp:
        root=Path(tmp); stage=root/"stage"; home=root/"home";home.mkdir()
        env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"HOME":str(home),"XDG_CACHE_HOME":str(home/".cache"),"LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}
        for k in ("DISPLAY","XAUTHORITY"):
            if k in os.environ:env[k]=os.environ[k]
        base=stage/"config/includes.chroot"; apps=base/"opt/quenne/gen3"
        def prep():
            run([sys.executable,str(source/"gen3/live/prepare.py"),str(stage)],root,env)
            files=[p for p in apps.rglob("*") if p.is_file()]
            check(len(files)>0,"No staged native files")
            for p in files:
                check(sha(p)==sha(source/"gen3"/p.relative_to(apps)),"Staged file digest mismatch")
            return f"{len(files)} staged native source files match source SHA-256"
        attempt("staged-source-integrity",prep)
        def wrappers():
            paths=list((base/"usr/local/bin").glob("quenne-*"))
            check(len(paths)>=14,"Missing launchers")
            count=0
            for p in paths:
                check(p.stat().st_mode & 0o111,"Missing executable bit")
                run(["sh","-n",str(p)],root,env)
                target=re.search(r"exec python3 (/opt/quenne/[^\s]+\.py)",p.read_text())
                if target:
                    check((base/target.group(1).lstrip("/")).is_file(),"Missing staged launcher target")
                    count+=1
            return f"{len(paths)} shell launchers checked; {count} staged Python targets present"
        attempt("launcher-layout",wrappers)
        def service():
            service=base/"etc/systemd/system/quenne-boot-probe.service"
            link=base/"etc/systemd/system/graphical.target.wants/quenne-boot-probe.service"
            probe=base/"usr/local/bin/quenne-boot-probe"
            check(link.is_symlink() and link.resolve()==service.resolve(),"Service link missing")
            check("ExecStart=/usr/local/bin/quenne-boot-probe" in service.read_text(),"Missing service executable")
            check("QUENNE_LIVE_BOOT_OK v0.3.0-beta.6.2 firmware=%s" in probe.read_text(),"Probe contract mismatch")
            return "Staged unit, link and guest marker inspected; not systemd boot"
        attempt("boot-service-layout",service)
        def py(path,*args):
            return run([sys.executable,str(apps/path),*args],root,env)
        def catalog():
            result=py("software_center/software_center.py","list")
            lines=result.splitlines()
            check(len(lines)==12 and any("firefox" in x for x in lines),"Unexpected catalog")
            return f"Native CLI listed {len(lines)} curated APT applications; no installation"
        attempt("software-list",catalog)
        def hw():
            dest=root/"hardware.json"
            py("live/assurance.py","probe","--output",str(dest))
            report=json.loads(dest.read_text())
            check(report["schema"]=="quenne-hardware-observation-v1" and report["compatibility_certified"] is False,"Invalid probe")
            return "Native read-only hardware observation generated"
        attempt("hardware-observation",hw)
        def fixed():
            dest=root/"fixed.json"
            py("application_center/verification.py","probe","--output",str(dest))
            data=json.loads(dest.read_text())
            check(data["outcome"]=="probe-pass" and data["exitCode"]==0,"Fixed probe failed")
            return "Actual isolated fixed Python subprocess passed"
        attempt("builtin-native-probe",fixed)
        def resources():
            result=json.loads(py("application_center/lifecycle.py","sample","--seconds","0.2"))
            check(result["source"]=="linux-local" and 0<=result["cpuUsedPercent"]<=100,"Invalid CPU sample")
            check(result["recommendation"]["automaticChanges"] is False,"Unexpected automatic changes")
            return "Actual read-only Linux CPU/memory/storage sample"
        attempt("resource-observation",resources)
        def registry():
            data=json.loads(py("application_center/candidate_registry.py"))
            check(data["nativeVerified"]==0 and data["publicRepositories"]>0,"Unexpected candidate registry")
            return "Native public catalog parsed; no project executed"
        attempt("application-registry",registry)
        def offline_web():
            web=base/"opt/quenne/web"
            files=list(web.iterdir())
            check((web/"index.html").is_file() and not any(p.name.startswith("test-") for p in files),"Invalid offline bundle")
            for p in files:
                check(sha(p)==sha(source/"gen3/software_center/web"/p.name),"Offline file digest mismatch")
            return f"{len(files)} offline files hash-matched; no browser/server test"
        attempt("offline-bundle",offline_web)
        if gui:
            # Seed temporary cache from bundled public snapshot to avoid auto-sync.
            def app_gui():
                catalog_data=json.loads((apps/"application_center/catalog.json").read_text())
                cache=Path(env["XDG_CACHE_HOME"])/"quenne-nexus/catalog-v2.json"
                cache.parent.mkdir(parents=True,exist_ok=True)
                cache.write_text(json.dumps({"rows":catalog_data["repositories"],"syncedAt":time.time(),"changes":{"added":[],"removed":[],"renamed":[]}}))
                return gui_window(apps/"application_center/center.py","Application Center",root,env)
            attempt("desktop-gui",lambda:gui_window(apps/"desktop/desktop.py","GEN III BETA 5",root,env))
            attempt("application-center-gui",app_gui)
        else:
            skip("desktop-gui","Dedicated X display unavailable or not requested")
            skip("application-center-gui","Dedicated X display unavailable or not requested")
    return {"schema":SCHEMA,"source_commit":commit,"created_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"scope":"Linux user-space staging and process checks; not booted ISO or physical hardware","gui_requested":gui,"results":results,"physical_certified":False,"iso_boot_certified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument("--source-commit",required=True)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--gui",action="store_true")
    a=p.parse_args()
    if a.output.exists():p.error("Fresh output path required")
    report=validate(a.source,a.source_commit,a.gui)
    with a.output.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2);f.write("\n")
    print(json.dumps(report,indent=2))
    return int(any(r["status"]=="fail" for r in report["results"]))

if __name__=="__main__":
    raise SystemExit(main())

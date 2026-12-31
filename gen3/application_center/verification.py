"""Local execution evidence, never a certificate of application correctness.

The fixed probe executes only a built-in deterministic Python check. Container
execution is opt-in and delegates to the existing guarded rootless launcher.
The supplied repository/commit/image association is operator-asserted.
"""
import argparse
import datetime
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from native_launch import launch_plan, execute

SCHEMA = "quenne-native-evidence-v1"
ID = re.compile(r"[1-9][0-9]{0,23}")
SHA = re.compile(r"[0-9a-f]{40}")
PROBE = "import json, hashlib; assert hashlib.sha256(b'abc').hexdigest() == 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'; print(json.dumps({'probe':'quenne-fixed-v1','sum':sum(range(101))}))"
TOKEN = {"probe":"quenne-fixed-v1","sum":5050}

def identity(repo_id, commit, image):
    if not isinstance(repo_id,str) or not ID.fullmatch(repo_id) or not isinstance(commit,str) or not SHA.fullmatch(commit):
        raise ValueError("Valid public repository ID and full lowercase commit required")
    launch_plan(image)
    return {"repositoryId":repo_id,"commit":commit,"image":image}

def report(kind, started, outcome, exit_code=None, **fields):
    return {"schema":SCHEMA,"reportId":str(uuid.uuid4()),"createdAt":datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z"),"kind":kind,"hostSystem":platform.system(),"architecture":platform.machine(),"durationMs":max(0,round((time.monotonic()-started)*1000)),"outcome":outcome,"exitCode":exit_code,**fields}

def probe(*, runner=subprocess.run):
    started=time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="quenne-probe-") as cwd:
            result=runner([sys.executable,"-I","-S","-c",PROBE],cwd=cwd,env={},capture_output=True,text=True,check=False,timeout=10)
        valid=False
        if result.returncode==0:
            try:valid=json.loads(result.stdout)==TOKEN
            except (ValueError,TypeError):pass
        return report("builtin-probe",started,"probe-pass" if valid else "probe-fail",result.returncode,probe="quenne-fixed-v1")
    except (OSError,subprocess.SubprocessError):
        return report("builtin-probe",started,"blocked-or-error",probe="quenne-fixed-v1")

def container_plan(repo_id,commit,image):
    ident=identity(repo_id,commit,image)
    return {"schema":"quenne-native-test-plan-v1",**ident,"argv":launch_plan(image),"mode":"plan-only","executed":False,"imageBinding":"operator-asserted","requires":"Reviewed local digest, rootless Podman/cgroup v2, explicit interactive approval"}

def container_test(repo_id,commit,image,*,approved=False,launcher=execute):
    ident=identity(repo_id,commit,image)
    if approved is not True:raise ValueError("Explicit approval required")
    started=time.monotonic()
    fields={**ident,"imageBinding":"operator-asserted"}
    try:
        code=launcher(image,approved=True)
        # 125-127 may be Podman or command errors, not proof that app started.
        outcome="exit-zero" if code==0 else "engine-or-command-error" if code in (125,126,127) else "exit-nonzero"
        return report("container-smoke",started,outcome,code,**fields)
    except (ValueError,OSError,subprocess.SubprocessError,AttributeError):
        return report("container-smoke",started,"blocked-or-error",**fields)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    q=sub.add_parser("probe");q.add_argument("--output",type=Path)
    for mode in ("plan","container"):
        q=sub.add_parser(mode);q.add_argument("--repo-id",required=True);q.add_argument("--commit",required=True);q.add_argument("--image",required=True)
        if mode=="container":q.add_argument("--output",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.action=="plan":
            print(json.dumps(container_plan(a.repo_id,a.commit,a.image),indent=2));return 0
        if a.action=="probe":
            result=probe()
            if a.output:
                with a.output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2)
            else:print(json.dumps(result,indent=2))
            return 0 if result["outcome"]=="probe-pass" else 1
        container_plan(a.repo_id,a.commit,a.image)
        if not os.isatty(0):
            raise ValueError("Interactive terminal required")
        print("Repository ID:",a.repo_id,"\nCommit:",a.commit,"\nReviewed locally present image:",a.image)
        print("Image-source binding is operator-asserted; the smoke test does not certify correctness.")
        if input("Type VERIFY to approve this single guarded local execution: ")!="VERIFY":
            raise ValueError("Approval not granted")
        # Reserve an exclusive evidence file before running to avoid an overwrite.
        with a.output.open("x",encoding="utf-8") as f:
            result=container_test(a.repo_id,a.commit,a.image,approved=True)
            json.dump(result,f,indent=2)
        print("Evidence recorded:",a.output,"Outcome:",result["outcome"])
        return 0 if result["outcome"]=="exit-zero" else 1
    except (ValueError,OSError,EOFError) as e:p.exit(2,"Verification blocked: "+str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())

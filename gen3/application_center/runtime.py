"""Prepare empty versioned Python environments, manage selection records, plan rootless containers."""
import argparse
import json
import os
import re
import tempfile
import time
import venv
from pathlib import Path
from sync import valid_name
from compatibility import SHA

IMAGE=re.compile(r"^[a-z0-9][a-z0-9.:-]*/[a-z0-9][a-z0-9._/-]*@sha256:[0-9a-f]{64}$")
def container_plan(image):
    if not isinstance(image,str) or len(image)>300 or not IMAGE.fullmatch(image) or ".." in image or "//" in image:
        raise ValueError("Fully qualified digest-pinned image required")
    return {"mode":"plan-only","argv":["podman","run","--rm","--pull=never","--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--userns=keep-id","--pids-limit=128","--memory=512m","--cpus=1",image],"requires":["Reviewed image and digest","Rootless Podman","Image already present locally","Explicit human approval"],"executed":False}

def default_root():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")/"quenne-nexus"/"runtimes"

def check_identity(name,commit):
    if not valid_name(name) or not isinstance(commit,str) or not SHA.fullmatch(commit):
        raise ValueError("Valid repository name and 40-character commit required")
    return name.lower(),commit

def safe_dir(root,part,create=False):
    root=Path(root).resolve();p=root/part
    if p.is_symlink():raise ValueError("Symbolic link rejected")
    if create:p.mkdir(mode=0o700,exist_ok=True)
    if not p.is_dir() or p.resolve().parent!=root:raise ValueError("Unsafe or missing runtime directory")
    return p

def root_dir(root):
    p=Path(root)
    if p.is_symlink():raise ValueError("Symbolic link root rejected")
    p.mkdir(parents=True,exist_ok=True,mode=0o700)
    return p.resolve()

def atomic_json(path,obj):
    if path.is_symlink():raise ValueError("Symbolic link record rejected")
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
            tmp=Path(f.name);json.dump(obj,f,indent=2)
        os.replace(tmp,path)
    finally:
        if tmp is not None and tmp.exists():tmp.unlink()

def read_record(path):
    if path.is_symlink() or not path.is_file():raise ValueError("Missing or unsafe record")
    return json.loads(path.read_text(encoding="utf-8"))

def prepare(name,commit,root=None,builder=None):
    name,commit=check_identity(name,commit);root=root_dir(root or default_root())
    app=safe_dir(root,name,True);version=app/commit
    if version.exists() or version.is_symlink():raise ValueError("Version already exists; select it if complete")
    version.mkdir(mode=0o700)
    env=version/"venv"
    # No project source, pip, dependencies or system-site packages.
    builder=builder or venv.EnvBuilder(with_pip=False,system_site_packages=False,symlinks=False)
    builder.create(env)
    record={"name":name,"commit":commit,"kind":"empty-python-venv","createdAt":time.time(),"packagesInstalled":0,"projectExecution":False,"securitySandbox":False}
    atomic_json(version/"record.json",record)
    return record

def select(name,commit,root=None):
    name,commit=check_identity(name,commit);root=root_dir(root or default_root())
    app=safe_dir(root,name);version=safe_dir(app,commit)
    record=read_record(version/"record.json")
    env=safe_dir(version,"venv")
    if record.get("name")!=name or record.get("commit")!=commit or record.get("kind")!="empty-python-venv" or not (env/"pyvenv.cfg").is_file():
        raise ValueError("Runtime record incomplete or mismatched")
    pointer={"name":name,"commit":commit,"selectedAt":time.time(),"execution":False}
    atomic_json(app/"selected.json",pointer)
    return pointer

def list_versions(name,root=None):
    if not valid_name(name):raise ValueError("Invalid repository name")
    root=root_dir(root or default_root());app=root/name.lower()
    if not app.exists():return []
    app=safe_dir(root,name.lower());records=[]
    for p in sorted(app.iterdir()):
        if not SHA.fullmatch(p.name) or p.is_symlink() or not p.is_dir():continue
        try:
            r=read_record(p/"record.json")
            if r.get("name")==name.lower() and r.get("commit")==p.name:records.append(r)
        except (OSError,ValueError,AttributeError):continue
    return records

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);subs=parser.add_subparsers(dest="action",required=True)
    for action in ("prepare","select"):
        p=subs.add_parser(action);p.add_argument("name");p.add_argument("commit")
    subs.add_parser("list").add_argument("name");subs.add_parser("container-plan").add_argument("image")
    a=parser.parse_args(argv)
    try:
        if a.action=="prepare":r=prepare(a.name,a.commit)
        elif a.action=="select":r=select(a.name,a.commit)
        elif a.action=="list":r=list_versions(a.name)
        else:r=container_plan(a.image)
        print(json.dumps(r,indent=2));return 0
    except (OSError,ValueError,TypeError,AttributeError) as err:parser.exit(2,"Runtime operation blocked: "+str(err)+"\n")
if __name__=="__main__":raise SystemExit(main())

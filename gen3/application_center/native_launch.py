"""Explicit native launch of an already-local, reviewed digest-pinned container.

No network pull, repository clone, build, shell, privilege escalation or imports.
Rootless Podman is required; this is defense in depth, not a security guarantee.
"""
import argparse
import json
import os
import subprocess
from pathlib import Path
from runtime import container_plan

PODMAN="/usr/bin/podman"

def launch_plan(image):
    base=container_plan(image)["argv"]
    registry=image.split("/",1)[0]
    if not ("." in registry or ":" in registry or registry=="localhost"):
        raise ValueError("Fully qualified registry host required")
    # Do not inherit proxy variables or share host namespaces/mounts.
    return [PODMAN,"--remote=false",*base[1:-1],"--http-proxy=false","--ipc=private","--pid=private","--image-volume=ignore","--systemd=false","--cgroups=enabled","--timeout=60",image]

def execute(image, *, approved=False, runner=subprocess.run):
    argv=launch_plan(image)
    if not approved:
        raise ValueError("Explicit approval required")
    if os.geteuid()==0:
        raise ValueError("Run as an unprivileged local user, never root")
    if runner is subprocess.run and not Path(PODMAN).is_file():
        raise ValueError("Install rootless Podman locally before launch")
    info=runner([PODMAN,"--remote=false","info","--format","json"],capture_output=True,text=True,check=True,timeout=15)
    host=json.loads(info.stdout).get("host",{})
    if host.get("security",{}).get("rootless") is not True or host.get("cgroupVersion")!="v2":
        raise ValueError("Rootless Podman and cgroup v2 required")
    controllers=host.get("cgroupControllers")
    if not isinstance(controllers,list) or not {"cpu","memory","pids"}.issubset(controllers):
        raise ValueError("Required delegated CPU, memory and PID controllers unavailable")
    # A missing local image fails because pull=never. No user-supplied flags or argv.
    result=runner(argv,check=False)
    return result.returncode

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    for action in ("plan","run"):
        q=sub.add_parser(action);q.add_argument("image")
    a=p.parse_args(argv)
    try:
        plan=launch_plan(a.image)
        if a.action=="plan":
            print(json.dumps({"mode":"plan-only","argv":plan,"executed":False},indent=2));return 0
        print("Reviewed image:",a.image,"\nRootless local run, network disabled, read-only filesystem, capped resources, 60 second timeout. Image must already be local.")
        if not os.isatty(0) or input("Type RUN to approve this single launch: ")!="RUN":
            raise ValueError("Interactive approval not granted")
        return execute(a.image,approved=True)
    except (ValueError,OSError,subprocess.SubprocessError,AttributeError,EOFError) as e:
        p.exit(2,"Launch blocked: "+str(e)+"\n")
if __name__=="__main__":
    raise SystemExit(main())

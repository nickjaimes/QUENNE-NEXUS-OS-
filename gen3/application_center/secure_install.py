"""Strictly curated APT install gateway. Never executes GitHub repository code."""
import argparse
import json
import platform
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

CATALOG = Path(__file__).resolve().parent.parent / "software_center" / "catalog.json"
GATES = ["--no-remove","-o","APT::Get::AllowUnauthenticated=false","-o","Acquire::AllowInsecureRepositories=false","-o","Acquire::AllowDowngradeToInsecureRepositories=false","-o","APT::Get::allow-Downgrades=false","-o","APT::Get::allow-Change-Held-Packages=false","-o","APT::Get::allow-Remove-Essential=false","-o","APT::Get::Assume-Yes=false","-o","APT::Get::force-yes=false"]

def build_plan(app_id, catalog):
    app=next((a for a in catalog if a.get("id")==app_id),None)
    if app is None or not re.fullmatch(r"[a-z0-9-]+",app_id) or not isinstance(app.get("apt"),str) or not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*",app["apt"]):
        raise ValueError("Package not in curated APT catalog")
    args=[*GATES,"install","--",app["apt"]]
    return {"id":app_id,"package":app["apt"],"simulation":["apt-get","-s",*args],"install":["sudo","apt-get",*args]}

def main(argv=None,catalog=None,runner=None,confirm=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("plan","install"))
    parser.add_argument("app")
    args=parser.parse_args(argv)
    if catalog is None:catalog=json.loads(CATALOG.read_text(encoding="utf-8"))
    try: plan=build_plan(args.app,catalog)
    except ValueError as err:parser.error(str(err))
    print("Simulation:",shlex.join(plan["simulation"]),flush=True)
    print("Install:",shlex.join(plan["install"]),flush=True)
    if args.action=="plan":return 0
    if platform.system()!="Linux" or not sys.stdin.isatty() or not shutil.which("apt-get") or not shutil.which("sudo"):
        print("Requires an interactive Linux terminal with APT and sudo.",file=sys.stderr)
        return 2
    runner=runner or subprocess.run
    confirm=confirm or input
    try:
        # No shell, no downloads during the simulation. A nonzero exit blocks installation.
        simulation=runner(plan["simulation"],timeout=120,check=False)
        if simulation.returncode!=0:
            print("Simulation failed; installation blocked.",file=sys.stderr)
            return 2
        print("Review the simulated changes and your configured APT trust sources. APT will request its own confirmation.")
        if confirm("Type INSTALL "+args.app+" to continue: ")!="INSTALL "+args.app:
            print("Cancelled; nothing installed.")
            return 1
        return runner(plan["install"],check=False).returncode
    except (OSError,subprocess.TimeoutExpired,EOFError,KeyboardInterrupt) as err:
        print("Operation stopped: "+str(err),file=sys.stderr)
        return 2

if __name__=="__main__":sys.exit(main())

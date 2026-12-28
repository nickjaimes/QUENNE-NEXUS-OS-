"""QUENNE Software Center: curated Linux package planning and local execution."""
import argparse
import json
import platform
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
APPS = {app["id"]: app for app in CATALOG}

def command(app_id, manager, operation):
    app = APPS.get(app_id)
    if not app or manager not in ("apt", "flatpak") or operation not in ("status","plan","install"):
        raise ValueError("Unknown application, manager or operation")
    package = app.get(manager)
    pattern = r"[a-z0-9][a-z0-9+.-]*" if manager == "apt" else r"[A-Za-z0-9]+(?:\.[A-Za-z0-9_-]+){2,}"
    if not isinstance(package, str) or not re.fullmatch(pattern, package):
        raise ValueError("No approved package for this manager")
    if manager == "apt":
        if operation == "status":
            return ["dpkg-query", "-W", "-f=${Status}", "--", package]
        if operation == "plan":
            return ["apt-get", "-s", "install", "--", package]
        return ["sudo", "apt-get", "install", "--", package]
    if operation == "status":
        return ["flatpak", "info", "--user", package]
    return ["flatpak", "install", "--user", "flathub", package]

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list","status","plan","install"))
    parser.add_argument("app", nargs="?", choices=sorted(APPS))
    parser.add_argument("--manager", choices=("apt","flatpak"),default="apt")
    args = parser.parse_args(argv)
    if args.action == "list":
        for app in CATALOG:
            if app.get(args.manager):
                print(f'{app["id"]:14} {app["name"]:18} {app[args.manager]}')
        return 0
    if not args.app:
        parser.error("an application ID is required")
    try:
        cmd = command(args.app,args.manager,args.action)
    except ValueError as exc:
        parser.error(str(exc))
    print(shlex.join(cmd), flush=True)
    if args.action == "plan" and args.manager == "flatpak":
        print("Command preview only; no Flatpak transaction performed.")
        return 0
    if platform.system() != "Linux":
        print("Execution requires Linux.", file=sys.stderr)
        return 2
    if not shutil.which(cmd[0]):
        print(f"Required tool unavailable: {cmd[0]}", file=sys.stderr)
        return 2
    if args.action == "install":
        manager_tool = "apt-get" if args.manager == "apt" else "flatpak"
        if not shutil.which(manager_tool):
            print(f"Required tool unavailable: {manager_tool}", file=sys.stderr)
            return 2
        if not sys.stdin.isatty():
            print("Installation requires an interactive terminal.", file=sys.stderr)
            return 2
        try:
            confirmed = input("Run this package-manager command? Type INSTALL to confirm: ") == "INSTALL"
        except (EOFError, KeyboardInterrupt):
            confirmed = False
        if not confirmed:
            print("Cancelled; nothing installed.")
            return 1
        return subprocess.call(cmd)
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        print("Package query timed out.",file=sys.stderr)
        return 2
    if args.action == "status":
        installed = result.returncode == 0 and (args.manager != "apt" or result.stdout == "install ok installed")
        print("Installed" if installed else "Not confirmed installed")
        if result.stderr:
            print(result.stderr.strip(),file=sys.stderr)
        return 0 if installed else 1
    print(result.stdout, end="")
    print(result.stderr,end="",file=sys.stderr)
    return result.returncode

if __name__ == "__main__":
    sys.exit(main())

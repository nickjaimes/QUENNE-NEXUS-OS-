"""Prepare a clean Debian live-build tree for the QUENNE NEXUS Beta 6 image."""
import argparse
import json
import shutil
import sys
from pathlib import Path

from boot_contract import VERSION, PREFIX
PACKAGE_LIST = """live-boot
live-config
live-config-systemd
task-xfce-desktop
python3
python3-tk
python3-venv
flatpak
git
firefox-esr
libreoffice-writer
network-manager
pciutils
usbutils
util-linux
"""
CONFIG = ("lb","config","--mode","debian","--distribution","trixie","--architecture","amd64",
          "--binary-image","iso-hybrid","--bootloaders","syslinux grub-efi",
          "--archive-areas","main","--debian-installer","none",
          "--bootappend-live","boot=live components username=quenne hostname=quenne-nexus console=tty0 console=ttyS0,115200n8 loglevel=4",
          "--apt-secure","true","--apt-recommends","true","--iso-volume","QUENNE_NEXUS_B6")
NATIVE = ("gen3/desktop/desktop.py","gen3/software_center/software_center.py","gen3/software_center/catalog.json","gen3/live/hardware.py","gen3/live/assurance.py","gen3/live/boot_contract.py","gen3/live/smoke.py","gen3/application_center/center.py","gen3/application_center/catalog.json","gen3/application_center/sync.py","gen3/application_center/compatibility.py","gen3/application_center/secure_install.py","gen3/application_center/dependencies.py","gen3/application_center/runtime.py","gen3/application_center/lifecycle.py","gen3/application_center/registry.py","gen3/application_center/native_launch.py","gen3/application_center/candidate_registry.py","gen3/application_center/verification.py","gen3/application_center/distribution.py")
SERVICE = """[Unit]
Description=QUENNE live boot smoke marker
After=multi-user.target
ConditionKernelCommandLine=boot=live

[Service]
Type=oneshot
ExecStart=/usr/local/bin/quenne-boot-probe
StandardOutput=journal

[Install]
WantedBy=graphical.target
"""
PROBE = """#!/bin/sh
set -eu
test -r /opt/quenne/gen3/desktop/desktop.py
test -r /opt/quenne/gen3/software_center/catalog.json
python3 -c 'import tkinter'
grep -qw 'boot=live' /proc/cmdline
firmware=bios
if [ -d /sys/firmware/efi ]; then firmware=uefi; fi
printf '@MARKER@ firmware=%s\\n' "$firmware"
if [ -c /dev/ttyS0 ]; then printf '@MARKER@ firmware=%s\\n' "$firmware" > /dev/ttyS0; fi
""".replace("@MARKER@", PREFIX)
def write(base,relative,data,mode=0o644):
    p=base/relative
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(data,encoding="utf-8")
    p.chmod(mode)

def prepare(source,work):
    source,work=Path(source).resolve(),Path(work).resolve()
    if work==source or work in source.parents:
        raise ValueError("Build directory must be separate from the source checkout")
    for name in NATIVE:
        if not (source/name).is_file():
            raise FileNotFoundError(source/name)
    if work.exists() and any(work.iterdir()):
        raise ValueError("Build directory must be empty; use a new directory for each build")
    work.mkdir(parents=True,exist_ok=True)
    base=work/"config/includes.chroot"
    for name in NATIVE:
        dest=base/"opt/quenne"/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/name,dest)
    web=source/"gen3/software_center/web"
    if not (web/"index.html").is_file():
        raise FileNotFoundError(web/"index.html")
    for item in web.iterdir():
        if item.is_file() and item.suffix in (".html",".css",".mjs",".json") and not item.name.startswith("test-"):
            dest=base/"opt/quenne/web"/item.name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(item,dest)
    write(work,"config/package-lists/quenne.list.chroot",PACKAGE_LIST)
    write(base,"usr/local/bin/quenne-desktop","#!/bin/sh\nexec python3 /opt/quenne/gen3/desktop/desktop.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-software","#!/bin/sh\nexec python3 /opt/quenne/gen3/software_center/software_center.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-applications","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/center.py \"$@\"\n",0o755)
    write(base,"usr/share/applications/quenne-applications.desktop","[Desktop Entry]\nType=Application\nName=QUENNE Application Center\nExec=quenne-applications\nIcon=system-software-install\nTerminal=false\nCategories=System;\n")
    write(base,"usr/local/bin/quenne-assess","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/compatibility.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-secure-install","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/secure_install.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-dependencies","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/dependencies.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-runtime","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/runtime.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-lifecycle","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/lifecycle.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-registry","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/registry.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-launch","#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/native_launch.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-candidates",'#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/candidate_registry.py "$@"\n',0o755)
    write(base,"usr/local/bin/quenne-verify",'#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/verification.py "$@"\n',0o755)
    write(base,"usr/local/bin/quenne-package",'#!/bin/sh\nexec python3 /opt/quenne/gen3/application_center/distribution.py "$@"\n',0o755)
    write(base,"usr/local/bin/quenne-assurance",'#!/bin/sh\nexec python3 /opt/quenne/gen3/live/assurance.py "$@"\n',0o755)
    write(base,"usr/local/bin/quenne-hardware","#!/bin/sh\nexec python3 /opt/quenne/gen3/live/hardware.py \"$@\"\n",0o755)
    write(base,"usr/local/bin/quenne-web-lab","#!/bin/sh\nexec python3 -m http.server 8765 --bind 127.0.0.1 --directory /opt/quenne/web\n",0o755)
    write(base,"usr/share/applications/quenne-desktop.desktop","[Desktop Entry]\nType=Application\nName=QUENNE Desktop\nExec=quenne-desktop\nIcon=computer\nTerminal=false\nCategories=System;\n")
    write(base,"usr/local/bin/quenne-boot-probe",PROBE,0o755)
    write(base,"etc/systemd/system/quenne-boot-probe.service",SERVICE)
    link=base/"etc/systemd/system/graphical.target.wants/quenne-boot-probe.service"
    link.parent.mkdir(parents=True,exist_ok=True)
    link.symlink_to("../quenne-boot-probe.service")
    write(base,"etc/quenne-release",f"QUENNE NEXUS OS {VERSION}\nDebian 13 (trixie) amd64 live research image\n")
    write(work,"quenne-build-plan.json",json.dumps({"version":VERSION,"architecture":"amd64","distribution":"trixie","config":list(CONFIG),"packages":PACKAGE_LIST.splitlines(),"installer":False,"boot_menu_timeout_seconds":5},indent=2)+"\n")
    return work

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workdir",type=Path)
    parser.add_argument("--source",type=Path,default=Path(__file__).resolve().parents[2])
    args=parser.parse_args()
    prepare(args.source,args.workdir)
    print("Prepared live-build configuration:",args.workdir)
    return 0
if __name__=="__main__": sys.exit(main())



"""Copy Debian live-build bootloader templates and enforce finite boot menus."""
import argparse
import re
import shutil
from pathlib import Path

def patch_isolinux(text):
    result,n=re.subn(r"(?im)^\s*timeout\s+\d+\s*$","timeout 50",text)
    if n!=1: raise ValueError("Expected exactly one ISOLINUX timeout directive")
    return result.rstrip()+"\n"

def patch_grub(text):
    result,n=re.subn(r"(?m)^\s*set\s+timeout\s*=.*$","set timeout=5",text)
    if n>1: raise ValueError("Unexpected multiple GRUB timeout directives")
    if n==0: result="set timeout=5\nset timeout_style=menu\n"+text
    return result.rstrip()+"\n"

def apply(work,templates=Path("/usr/share/live/build/bootloaders")):
    work=Path(work);templates=Path(templates)
    for directory,name,patch in (("isolinux","isolinux.cfg",patch_isolinux),("grub-pc","config.cfg",patch_grub)):
        src=templates/directory
        dst=work/"config"/"bootloaders"/directory
        if not (src/name).is_file(): raise FileNotFoundError(src/name)
        if dst.exists() and any(dst.iterdir()): raise FileExistsError(dst)
        shutil.copytree(src,dst,symlinks=True,dirs_exist_ok=True)
        p=dst/name
        p.write_text(patch(p.read_text()),encoding="utf-8")
    print("Configured BIOS and GRUB auto-boot timeouts: 5 seconds")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("work",type=Path);p.add_argument("--templates",type=Path,default=Path("/usr/share/live/build/bootloaders"))
    a=p.parse_args();apply(a.work,a.templates)

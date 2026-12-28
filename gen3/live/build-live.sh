#!/bin/bash
# Use only in a disposable Debian amd64 builder VM/container.
set -euo pipefail
if [ "$#" -ne 1 ]; then echo "Usage: bash build-live.sh NEW_BUILD_DIRECTORY" >&2; exit 2; fi
if [ "$(id -u)" -ne 0 ]; then echo "Live image build requires root inside a dedicated disposable Debian builder." >&2; exit 2; fi
if [ "$(uname -m)" != x86_64 ]; then echo "Beta 6 builds on x86_64 only." >&2; exit 2; fi
for tool in lb python3 xorriso sha256sum; do command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 2; }; done
here="$(cd -- "$(dirname -- "$0")" && pwd)"
work="$(realpath -m -- "$1")"
python3 "$here/prepare.py" "$work"
cd -- "$work"
# Read checked-in fixed arguments from Python; never evaluate shell text.
mapfile -t config_args < <(python3 -c 'import json; print(*json.load(open("quenne-build-plan.json"))["config"],sep="\n")')
"${config_args[@]}"
python3 "$here/bootfix.py" "$work"
lb build 2>&1 | tee quenne-build.log
iso=live-image-amd64.hybrid.iso
test -s "$iso"
xorriso -indev "$iso" -report_el_torito plain > quenne-boot-record.txt 2>&1
# Require actual boot catalog entries for both requested platform types.
grep -Eiq 'El Torito boot img.*BIOS' quenne-boot-record.txt
grep -Eiq 'El Torito boot img.*UEFI' quenne-boot-record.txt
# Inspect the generated ISO, not merely the staged templates.
xorriso -osirrox on -indev "$iso" -extract /isolinux/isolinux.cfg quenne-isolinux.cfg -extract /boot/grub/config.cfg quenne-grub.cfg
grep -Eiq '^timeout[[:space:]]+50[[:space:]]*$' quenne-isolinux.cfg
grep -Eq '^set[[:space:]]+timeout[[:space:]]*=[[:space:]]*5[[:space:]]*$' quenne-grub.cfg
sha256sum "$iso" > SHA256SUMS
sha256sum -c SHA256SUMS
printf 'ISO assembled and boot catalog inspected: %s/%s\n' "$work" "$iso"

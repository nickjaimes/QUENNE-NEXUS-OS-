# GEN III BETA 6 — QUENNE NEXUS BOOTABLE LINUX FOUNDATION
v0.3.0-beta.6 · 28 December 2026 · QUENNE Research Institute

**Status: build-source candidate. No ISO or VM boot has been verified in the interactive development environment.** This milestone prepares a Debian 13 (trixie) amd64 live-image recipe, XFCE desktop, QUENNE Desktop/Software Center, offline browser lab, read-only hardware inventory, and an ISO checksum and diskless boot-test pipeline. It does not replace or fork the kernel, and the QUADRA-EDGE simulation claims remain unchanged.

## Build in an isolated Linux VM
Use a disposable Debian 13 x86-64 builder, preferably 8 GiB RAM and at least 30 GiB free disk, with networking to official Debian repositories. Avoid running the image builder as root on your everyday system. On Intel-based Macs, use a Debian x86-64 VM; Apple Silicon requires x86-64 emulation for this amd64 target or a future arm64 build. Native Secure Boot, Apple T2 boot policy, Wi-Fi/graphics firmware and physical hardware compatibility are not certified. The candidate uses Debian main only; missing non-free firmware can prevent devices from working.

In the dedicated VM, install the build prerequisites:
```sh
sudo apt-get update
sudo apt-get install live-build debootstrap xorriso squashfs-tools isolinux syslinux-common grub-efi-amd64-bin grub-pc-bin mtools dosfstools ca-certificates python3 rsync file
```

From the GEN III branch repository root, prepare only (no root, no package downloads):
```sh
python3 gen3/live/prepare.py "$HOME/quenne-prepared"
```
To actually build in a **different empty directory** in the disposable VM:
```sh
sudo bash gen3/live/build-live.sh "$HOME/quenne-build-beta6"
```
The wrapper calls Debian live-build using a fixed option list, collects the ISO, checks for both BIOS and UEFI El Torito records, and writes SHA256SUMS. Package repository snapshots and container base digests are not pinned, so this is a repeatable procedure, not a bit-for-bit reproducible or signed release. No install target or disk-writing operation is included.

## Boot test
After a successful build, verify the digest in the build directory with `sha256sum -c SHA256SUMS`. Install QEMU and OVMF in the isolated test VM; the following commands boot a virtual optical disk with no attached guest data disks and no network:
```sh
python3 gen3/live/smoke.py "$HOME/quenne-build-beta6/live-image-amd64.hybrid.iso" --firmware bios --log /tmp/quenne-bios.log
python3 gen3/live/smoke.py "$HOME/quenne-build-beta6/live-image-amd64.hybrid.iso" --firmware uefi --log /tmp/quenne-uefi.log
```
Each expects a fresh log filename. A pass requires the in-image systemd probe to detect the bundled desktop files and import tkinter, then emit the boot marker on the serial console. This proves basic live user-space startup only; it does not prove XFCE login, actual app launching, Secure Boot or physical hardware support.

When booted graphically, open QUENNE Desktop from XFCE Applications; the optional `quenne-software list` and `quenne-hardware` commands list the catalog and read-only hardware inventory. Start `quenne-web-lab` from a terminal, then open http://127.0.0.1:8765 in the guest. The loopback-only static server needs manual start; no remote command bridge is present. No persistent disk setup, partitioning, installer, recovery writes, or automatic USB flashing is provided. Test a candidate in a diskless VM first. If later creating a live USB, use a reputable ISO writer, verify checksum and carefully select an expendable USB drive; it will overwrite that device. Never select the Mac system drive.

## Evidence and licensing
The workflow is configured to upload the candidate ISO and checksum, then attempt BIOS and UEFI smoke tests and retain logs. A successful build and boot logs must be inspected before claiming readiness. A candidate is not a signed release. Debian components retain their own licenses; project license decisions and redistribution review are still required before broader binary release.
Run `python3 -m unittest discover -s gen3/live -v` for nine local unit checks; syntax validation uses `bash -n gen3/live/build-live.sh`.

Reference: Debian Live Manual https://live-team.pages.debian.net/live-manual/html/live-manual/customizing-contents.en and Debian trixie lb_config(1) https://manpages.debian.org/trixie/live-build/lb_config.1.en.html.

## Beta 6.1 boot validation repair

The first ISO assembled and passed the boot-catalog and SHA-256 checks, but the BIOS serial log was empty after ten minutes. Debian trixie live-build's ISOLINUX template uses an indefinite timeout by default; the repair sets the installed ISOLINUX and GRUB templates to five seconds and verifies both settings in the resulting ISO itself. The revised live probe checks the running firmware through /sys/firmware/efi and emits a versioned, firmware-specific marker directly to the serial device. The test harness captures guest screen evidence through QMP during each diskless optical boot and runs BIOS and UEFI independently. No boot marker is accepted for the wrong firmware or original candidate version.

The default boot menu timeout is the leading diagnosis, not proof that no other boot problem exists. Results require a new CI run. The earlier candidate remains unverified for live boot. Reference: https://live-team.pages.debian.net/live-manual/html/live-manual/customizing-binary.en.html.


## Phase IX — Native Boot & Hardware Compatibility Assurance
The current development candidate is **v0.3.0-beta.6.2**. See [Phase IX protocol, evidence and hardware gates](PHASE-IX.md). Beta 6 and 6.1 history above is retained. Prior boot results do not certify the new candidate.

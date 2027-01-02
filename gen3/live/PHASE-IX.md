# Phase IX — Native Boot & Hardware Compatibility Assurance
QUENNE Research Institute · 2 January 2027 JST · v0.3.0-beta.6.2

**Release state: repair candidate.** Prior Beta 6.1 build and checksum passed; combined diskless firmware test failed ([CI evidence](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/runs/52318592608)). The guest emitted a version token with a leading v, but the host marker matcher lacked it. Phase IX shares the marker protocol in one module and verifies the generated guest script. This fixes a source defect; it does not establish that the previous failure was solely caused by the mismatch.

## Native assurance
Use a dedicated Linux VM and a newly built ISO from [the live build guide](README.md). The existing guide includes historical Beta 6/6.1 observations. Phase IX build version is 0.3.0-beta.6.2.
    
    python3 gen3/live/assurance.py probe --output hardware-observation.json
    python3 gen3/live/assurance.py boot PATH_TO_NEW_ISO --firmware bios --log bios.log --output bios-receipt.json
    python3 gen3/live/assurance.py boot PATH_TO_NEW_ISO --firmware uefi --log uefi.log --output uefi-receipt.json

Use fresh output names. The probe observes Linux-visible architecture, kernel, CPU and memory, UEFI presence, readable Secure Boot setting and PCI class counts with bound drivers; no serial numbers, hardware addresses or identifiers, disk writes, package installs, device configuration, active network scans or driver loading. Missing/unreadable observations are unknown, not compatible. UEFI not visible does not establish BIOS on a container/restricted host. Bound drivers do not demonstrate device function. Secure Boot setting is not trust-chain verification.

The QEMU test is optical, diskless and network-disabled, using disposable UEFI variables. A candidate receipt contains image SHA-256 before/after, serial-log hash and byte count, expected firmware-specific marker, test exit code and scope. A match and zero exit demonstrate only the marked user-space stage under the requested virtual firmware, not a GUI, physical hardware, Secure Boot or signed release. Receipts are local unauthenticated records; compare hashes and authoritative CI logs independently. A failed or blocked run must not be relabeled as passed.

## Gates before physical use
1. Build a fresh image; inspect checksums and bootloader catalog.
2. Pass both BIOS and UEFI tests against the same SHA-256, inspect logs/screens.
3. Verify XFCE graphical session and basic user-space smoke tests in an isolated VM.
4. Separately validate each supported hardware model: display, keyboard, trackpad, network, sound, storage read-only, thermal and suspend behavior. Record OS/kernel/firmware and explicit evidence. No physical testing or certification has been performed here.
5. Review signing, trust chain, dependency licenses, reproducibility and deployment safety before distributing a release. No physical USB flashing or installation is authorized by this milestone.

## Verification
21 local Python tests passed, including marker cross-contract, hardware unknowns and aggregation, receipt mismatch/tamper and exclusive writes; existing shell syntax check passed. An actual Linux development-container read-only observation ran. This is not a target machine test. New CI workflow builds in a dedicated disposable runner container, then runs independent BIOS and UEFI receipts and uploads evidence even on failure. New ISO/boot results remain pending until authoritative workflow evidence is available. No code is run on the user's Mac.

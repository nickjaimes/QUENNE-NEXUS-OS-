# Phase IX — Native deployment validation and release gate
QUENNE Research Institute · 2 January 2027 JST

**Status: candidate.** This is supplemental validation of the Phase IX commit 04aed1ef6c0ae315ab404b31cd803de5c7603eeb. It is intentionally separate from the running ISO firmware workflow. No boot code or image inputs are modified by this supplemental change.

## Evidence
The [Phase IX firmware run](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/runs/53283924228) built the fresh ISO, verified checksum/boot catalog and uploaded the candidate; BIOS/UEFI smoke stage was running at the recorded observation. Check the authoritative run for the final result and receipts.

[Local native evidence](evidence/development-native-validation.json): nine actual Linux user-space checks passed. The source files used for staging were independently checked against Git blob object hashes. Twenty native files staged and matched SHA-256, all 17 wrapper shell scripts passed syntax checks and 15 targeted Python entry points existed. Actual native CLI list, hardware observation, fixed probe, Linux resource observation and public candidate directory ran; 13 offline files matched source. Unit layout and marker inspected only. GUI tests were not run locally (no dedicated X display). No packages installed and no test on the user's Mac.

## Reproduce
From the development checkout on an isolated Linux machine, use a fresh output path:
    
    python3 gen3/deployment/validate_native.py --source-commit "$(git rev-parse HEAD)" --output native-validation.json

The source commit argument is operator-asserted outside CI. The supplemental [native deployment workflow](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/workflows/nexus-native-deployment.yml) uses the actual checkout commit and dedicated Xvfb, then checks real mapped Tk windows from the staged Desktop and Application Center. The latter uses a temporary cache seeded with the bundled public catalog to avoid auto-sync; the GUI test does not launch applications or prove XFCE session startup. The test runner does not alter any system disk, install app packages, or execute downloaded projects. The CI setup installs its test dependencies on the disposable runner only.

## Release gate matrix
- ISO build, artifact and checksum/catalog: passed for Phase IX CI run above.
- BIOS and UEFI receipt for matching ISO hash: pending authoritative result at this snapshot.
- Staged Linux CLI/process checks: passed in development executor.
- Actual mapped Tk windows on dedicated virtual X display: pending CI.
- XFCE session and user workflows **inside the booted ISO**: unverified.
- Physical Intel/AMD target, Wi-Fi, sound, display, input, storage, battery/thermal/suspend: unverified.
- Secure Boot, signed release, installer and production deployment: unverified.

**Do not claim boot certification or advance the release gate based on the user-space tests alone.** Require authoritative matching firmware receipts and subsequently a supervised disposable VM or target-machine test with explicit permission. Do not flash or install the candidate on a production device.

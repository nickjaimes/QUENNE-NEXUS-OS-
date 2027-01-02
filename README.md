# QUENNE NEXUS OS
### Adaptive Hybrid Intelligence Operating System
**QUENNE Research Institute, Japan · Founder: Nicolas E. Santiago**

## QUADRA-EDGE persistent performance memory v1.0

Versioned local SQLite profiles, measured recalibration, explicit promotion, monitoring and rollback. In the disposable CPU-only demonstration, a smoothing route improved while an intentionally reversed probability route was rejected. See [engineering guide](gen3/PERFORMANCE-MEMORY-QUADRA-EDGE.md) and [measured evidence](gen3/performance-memory-evidence.json). Phase IX physical validation remains pending; Phase X has not begun.

## QUADRA-EDGE multi-workload intelligence & adaptive performance learning

[Multi-workload pilot guide](gen3/MULTIWORKLOAD-QUADRA-EDGE.md) · 3 January 2027 JST. Four numerical tasks, eight contexts (4/16 cases), two CPU-backed implementations, 144 calibration observations with correctness-gated EWMA learning. Frozen profile succeeded on all eight distinct synthetic evaluation batches; 7/8 selected the specialized formula and 7/8 had the fastest held-out median. [Receipt](gen3/multiworkload-results.json) and [profile](gen3/multiworkload-profile.json). No physical accelerator, end-to-end speed, energy or cross-hardware claim. Phase IX and Phase X gate unchanged.

## QUADRA-EDGE adaptive feature optimization & engine selection

[Adaptive pilot guide](gen3/ADAPTIVE-QUADRA-EDGE.md) · 3 January 2027 JST. 199 validation policy trials; selected 32 ranked raw pixels, 314/359 historical holdout correct (87.47%) vs same-fit raw baseline 317/359 (88.30%). Observed median 4.197 ms vs 8.710 ms per 64 cases (51.8% reduction, three additional errors). [Measured receipt](gen3/adaptive-feature-results.json) and [frozen model](gen3/adaptive-feature-model.json). No fresh holdout, specialized accelerator, energy, or cross-hardware verification. Phase IX ISO and Phase X gate unchanged.

## QUADRA-EDGE real-world dataset validation & cross-hardware protocol

[Real-world benchmark guide](gen3/REALWORLD-QUADRA-EDGE.md) · 2 January 2027 JST. Labeled 1,797-image handwritten digits dataset, held-out 359 images, fixed nearest-centroid classifier. Raw baseline 89.14%; four-engine transformed feature fusion 79.39% and slower on the one measured development executor. [Raw benchmark receipt](gen3/realworld-benchmark-results.json). Matching-receipt comparator is implemented; independent hosts remain pending. Phase IX and Phase X unchanged.

## QUADRA-EDGE practical workload pilot v1.0

[Practical benchmark and reproduction guide](gen3/PRACTICAL-QUADRA-EDGE.md) · 2 January 2027 JST. Five synthetic practical workloads passed their numerical quality gates and seven local automated tests passed. Measured CPU timings and raw samples are recorded in [benchmark evidence](gen3/practical-benchmark-results.json); custom bounded inputs are supported by the local Python CLI. No specialized-hardware performance, field accuracy or energy advantage is claimed. This separate research track leaves the Phase IX ISO and physical release gate unchanged.

## Phase IX — Native Boot & Hardware Compatibility Assurance

**v0.3.0-beta.6.2 · Verified virtual-firmware boot candidate · 2 January 2027 JST.** Shared firmware marker protocol fixes the guest/host version-token mismatch. Both fresh diskless BIOS and UEFI QEMU user-space markers passed on the same unchanged ISO SHA-256; independent serial-log and artifact hash checks passed. Twenty-one local live-foundation tests and eleven independent staged native CI checks pass, including two mapped Tk windows on Xvfb. The exact unchanged ISO subsequently reached XFCE under UEFI QEMU; visual inspection confirmed both QUENNE Desktop and Application Center opened. Physical compatibility, Secure Boot and production installation are not certified. [Phase IX engineering and validation guide](gen3/live/PHASE-IX.md).

[Phase IX native deployment validation and operational gate](gen3/deployment/README.md) supplements the candidate with actual staged Linux user-space checks and a dedicated virtual-display CI harness. See the [verified firmware run](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/runs/53283924228), [native deployment CI](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/runs/53284896390), and the consolidated deployment gate for observed UEFI graphical startup and remaining hardware tests. [Guest display evidence](gen3/deployment/evidence/guest-display-report.json). Historical Beta 6.1 evidence below is retained; Phase IX supersedes its status.

**Supervised MacBook validation 001 (2 January 2027 JST):** the Founder booted the identical verified ISO in diskless, offline VirtualBox on an Intel MacBookPro16,4. Eight observed checks passed, including guest UEFI, XFCE, both QUENNE launcher windows, offline catalog, read-only live media and loopback-only networking. Shutdown was operator-reported. [Supervised validation record](gen3/deployment/MACBOOK-VALIDATION-001.md). Bare-metal and Secure Boot remain unverified.

GEN III — DUAL-FIRMWARE BOOT VALIDATION | v0.3.0-beta.6.1 | Repair candidate

[Beta 6 live-image build guide](gen3/live/README.md) provides a Debian 13 amd64 hybrid ISO recipe, XFCE desktop, QUENNE launcher and Software Center, offline browser lab, read-only hardware inventory, and diskless BIOS/UEFI test harness. The [public boot planner](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/#boot-foundation) exports manual validation plans. Original Beta 6 ISO assembled and passed checksum and boot-catalog checks, but legacy BIOS timed out with an empty serial log and UEFI was skipped ([original run](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/runs/52305371991)). Beta 6.1 configures five-second boot menus, confirms firmware-specific serial markers and captures VM screenshots. Fifteen Python tests and ten browser boot-plan assertions passed locally. [Independent BIOS/UEFI CI retest](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/runs/52318592608) was the historical Beta 6.1 failed validation record, superseded by Phase IX’s successful diskless boot tests. No physical USB flashing, installer, signed release, or custom kernel is claimed.

GEN III — LINUX DESKTOP ENVIRONMENT | v0.3.0-beta.5

[Beta 5 QUENNE Desktop](gen3/desktop/README.md) adds a local Tkinter workspace with a curated graphical launcher, read-only file browsing, bounded text previews and session theme selection. The [public desktop workspace](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/#desktop-workspace) has browser-local notes, windows, taskbar and preferences, and links to Beta 4 Software Center and Beta 3 fusion. Eight Python unit tests and thirteen browser state assertions passed; native graphical launch and VM validation remain pending. This is an application-level workspace, not a replacement Linux desktop session or bootable OS.

GEN III — LINUX APPLICATION INTEGRATION | v0.3.0-beta.4

[Beta 4 QUENNE Software Center](gen3/software_center/README.md) adds a curated 12-application catalog, APT and Flatpak command planning, local package status checks, and interactive confirmation-gated native installation. The [public Software Center](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/#software-center) runs in browser planning mode only. Beta 3 is retained below. No actual package installations or graphical application launch were validated; no bootable ISO or physical hardware scheduling is provided.

GEN III — ADAPTIVE QUADRA-EDGE FUSION | v0.3.0-beta.3

[Beta 3 adaptive fusion](gen3/BETA3-ADAPTIVE-FUSION.md) connects four CPU-hosted computational engines through explicit typed numerical transfers and bounded contrast-aware allocation. [Try the public browser lab](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/). The [Beta 2 virtual engines](gen3/BETA2-VIRTUAL-QUADRA.md) remain independently available (GitHub CI passed, run 52284237669). The [Beta 1 heterogeneous mesh](gen3/BETA1-HETEROGENEOUS.md) remains a separate authenticated remote CPU and model path with durable checkpoints. No specialized hardware or distributed fusion execution is claimed.

GEN II — BETA 4 | v0.2.0-beta.4 | Development branch

Beta 4 adds an approval-gated QUADRA-EDGE suite, read-only Linux accelerator discovery and release-validation tooling. Local Debian validation: 81 GEN II + five GEN I automated tests passed; supervisor and two-node loopback TLS smoke passed; Chromium unavailable. Release-readiness follow-up: strict X.509 test credentials, pinned CI host and opt-in local target evidence command; 85 GEN II + five GEN I tests passed locally. Ubuntu 24.04 CI passed the initial run; Fedora and browser CI require retesting. See [Beta 4 validation guide](gen2/BETA4-VALIDATION.md).

**[GEN II Beta — local runtime, console, setup and test guide](gen2/README.md)**. This branch adds measured telemetry, typed proposals with explicit approval, a bounded local job queue and optional model access. Alpha 2 adds pressure-aware CPU workload planning, deterministic opt-in model routing, digest-bound adaptive guards and execution-time resource checks. Alpha 3 adds durable redacted SQLite checkpoints and audit, restart interruption recovery without replay, resource-limited fixed CPU subprocesses, journal fail-closed gates and an Ollama job circuit breaker. Beta 1 adds explicitly enrolled mutual-TLS private compute nodes, approved bounded remote CPU workloads, and signed release staging/selection with verified rollback. 53 automated GEN II tests passed, plus real CLI crash/restart and two-node loopback process tests. Beta 2 adds dual opt-in remote single-node model placement (mock backend tested through real mutual TLS), PCI/power hints, power-aware placement heuristic and bounded classical quantum/neuron demonstrations. 65 automated GEN II tests passed. Beta 3 adds read-only trend and fault advisories, bounded supervised coordinator restart, fresh-approval replacement of pending remote proposals, a fixed-prompt local benchmark observation, and reproducible source packaging. 75 GEN II and five GEN I automated tests passed, plus real supervisor and two-node loopback TLS process tests. [Beta 3 resilience guide](gen2/BETA3-RESILIENCE.md). Physical multi-host networking, actual Ollama inference, accelerator execution and browser E2E remain pending. [Beta 2 guide](gen2/BETA2-HETEROGENEOUS.md). [Beta 1 deployment guide](gen2/BETA1-DEPLOYMENT.md). GEN I remains intact below and on `main`.

GEN I — FOUNDATION | v0.1.0 | Research prototype

QUENNE NEXUS OS explores an AI-native Linux user-space architecture: local intelligence, governed resource coordination, privacy-preserving knowledge, and hybrid compute research. It is not a bootable OS or replacement Linux kernel.

[Interactive research console](https://quenne-nexus-os.lemonyhoop4.chatgpt.site/) (private access may be required).

## Technical whitepaper

[QUENNE NEXUS OS — Technical Whitepaper, Revision 1.0](docs/QUENNE-NEXUS-OS-TECHNICAL-WHITEPAPER.md) · QRI-NEXUS-WP-001 · 24 December 2026. Comprehensive research architecture, subsystem specifications, threat model, test evidence, and stage-gated roadmap.

## Engineering and technical specifications

[QUENNE NEXUS OS — Engineering and Technical Specifications, Revision 1.0](docs/QUENNE-NEXUS-OS-ENGINEERING-SPECIFICATIONS.md) · QRI-NEXUS-ENG-001 · 24 December 2026. 104 traceable requirements, subsystem contracts, data and API specifications, security controls, verification criteria, and stage-gated engineering work packages.

## Quick start

On Linux with Python 3.9+:

```sh
git clone https://github.com/nickjaimes/QUENNE-NEXUS-OS-.git
cd QUENNE-NEXUS-OS-
python3 server.py
```

Open **http://127.0.0.1:8765**. Stop with Ctrl+C. No sudo, additional pip dependencies, or changes to host security settings are required. Use separate [official Ollama Linux installation instructions](https://docs.ollama.com/linux), start Ollama on loopback, and install a model to enable NEXUS MIND. Model discovery and chat use locally installed models; local inference is implemented but has not been validated with a live model in this release environment.

## Subsystems
| Module | GEN I implementation |
| --- | --- |
| CORE | Read-only host telemetry in local mode; browser metadata otherwise |
| MIND | Local Ollama discovery and chat |
| ADAPT | Workload placement policy simulation |
| SHIELD | Workspace confirmation and local activity audit, not antivirus |
| HEAL | Workspace setting checkpoints and diagnostics, not system rollback |
| MESH | Virtual node inventory and job allocation simulation |
| MEMORY | AES-GCM browser vault; PBKDF2 passphrase derivation |
| QUANTUM | Measurement sampling for four predefined two-qubit circuits |
| PHOTON | Optical link budget calculator |
| ECO | Workspace profiles and energy/cost estimates |
| SENSE | Virtual threshold rule evaluation |
| COMMAND | Restricted natural-language workspace command router |

## Project layout

- `server.py`: unprivileged loopback-only Python runtime and Ollama proxy.
- `web/`: responsive research console.
- `docs/ARCHITECTURE.md`: engineering specifications and security boundaries.
- `docs/ROADMAP.md`: milestone-oriented research plan.
- `tests/test_runtime.py`: automated loopback API smoke tests.

## Testing

```sh
python3 -m unittest discover -s tests -v
```

Optional JavaScript syntax check with Node.js: `node --check web/app.js`.

## Safety and privacy

The runtime listens on loopback only, checks the host and origin, and restricts model proxy operations. It never executes arbitrary shell commands. Browser data is local to its origin and profile. Encrypted vault entries cannot be recovered if the passphrase or browser storage is lost. Audit records are not tamper-proof. No host-level security enforcement, real hardware scheduling, operating system recovery, or quantum/photonic devices are implemented. Do not expose the prototype to a network or use it as a production security control.

## Licensing

No license has been selected. Public visibility does not grant permission to reuse, modify, or redistribute the source beyond rights GitHub's terms provide. Licensing will be decided by the project owner.

**Traditional systems manage computers. NEXUS researches how to coordinate computing intelligence.**



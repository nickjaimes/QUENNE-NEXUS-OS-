# QUENNE NEXUS OS
### Adaptive Hybrid Intelligence Operating System
**QUENNE Research Institute, Japan · Founder: Nicolas E. Santiago**

GEN III — HYPERCORE BETA 2 | v0.3.0-beta.2 | Experimental development branch

[Virtual QUADRA-EDGE Intelligence](gen3/BETA2-VIRTUAL-QUADRA.md) adds one approval-gated local control plane for four executable computational engines: exact native binary matrix computation, classical quantum statevector simulation, coherent optical interferometer simulation, and a recurrent discrete spiking neural network. All run on the host CPU with the Python standard library; specialized hardware and distributed four-layer execution are not claimed. The existing [Beta 1 heterogeneous mesh](gen3/BETA1-HETEROGENEOUS.md) remains separately available with independent CPU and exact-model requests, durable checkpoints and resource-aware placement. Beta 1 GitHub CI passed (run 52282398758); GEN II passed Ubuntu, Fedora and Chromium CI (run 52272013178). See the [GEN III research guide](gen3/README.md).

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

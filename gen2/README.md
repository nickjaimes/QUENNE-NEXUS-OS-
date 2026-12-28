# QUENNE NEXUS OS — GEN II Beta 4

**Version:** 0.2.0-beta.4 · **Status:** experimental local user-space prototype

GEN II moves from the GEN I concept console toward measured, policy-governed execution. Alpha 2 adds transparent adaptive workload planning, model selection and execution-time preflight checks. Alpha 3 adds local durable recovery checkpoints, a redacted SQLite audit, a resource-limited fixed CPU subprocess and a model failure cooldown. Beta 1 adds an explicitly enrolled authenticated private compute mesh and a local signed-release staging/rollback selector. Beta 2 adds opt-in remote model placement, read-only device/power capability reporting, and bounded classical quantum and neuron demonstrations. Beta 3 adds read-only health advisories, supervised coordinator process restart, operator-approved replacement of pending remote proposals, a fixed-prompt model performance observation, and reproducible source packaging. It is not a bootable Linux distribution, kernel modification, production security product, or autonomous administrator. GEN I remains on the main branch.

## Beta 4 — QUADRA-EDGE integration

A single explicitly approved, typed four-layer suite runs measured CPU work plus classical quantum, photonic link-budget and neuromorphic demonstrations. Linux DRM/accelerator class hints expand read-only inventory. Local Debian validation: 81 GEN II and five GEN I automated tests passed, with separate supervisor and loopback TLS smoke checks. Browser launch was blocked by missing Chromium; target-host and live Ollama checks remain pending. See [Beta 4 validation guide](BETA4-VALIDATION.md) for tests and remaining release gates.

## Quick start

Requirements: Python 3.9+ and a modern browser. Linux (physical or VM) is required for the resource-limited CPU worker and recommended for complete /proc and /sys telemetry. Linux is the supported platform for this research beta. No Python packages, root access, or external AI service are required for the default mode.

From the repository root:

```sh
cd gen2
python3 server.py
```

Open http://127.0.0.1:8766 in a browser on that same machine. Copy the per-launch session token printed in the terminal, keeping it private; paste it into the local console. Select an operation, review the exact proposal and digest, and explicitly approve it. Stop the server with Ctrl+C. Do not expose the service via a tunnel, port forwarding, reverse proxy or public interface.

### Beta 3 — supervised resilient intelligence

The bounded local monitor reports sustained pressure, runtime faults and an advisory 30-second extrapolation, never automatic host changes. The optional supervisor restarts a crashed coordinator with bounded backoff, fresh credentials and durable interruption recovery. A remote proposal can be replaced by one on a different eligible node before approval; the old proposal is cancelled and the replacement requires a fresh digest approval. No queued or running jobs are migrated. A fixed-prompt, allowlisted model benchmark reports one measured request (backend mock tested; live performance unverified). The deterministic source archive contains no state or credentials.

See [Beta 3 resilience and packaging guide](BETA3-RESILIENCE.md) for setup, limits, and deployment instructions.

### Beta 2 — heterogeneous hybrid intelligence

Beta 2 extends the existing trusted compute mesh with dual opt-in remote inference. The coordinator explicitly allows inference on an enrolled node; the node independently allowlists exact installed model names and provides conservative profiles. It selects a concrete node/model using CPU pressure, memory headroom and operator-defined profile rank/estimate, with an optional lowest observed package-power mode. The exact destination, model and prompt are bound to the operator's proposal digest; the node rechecks model installation, profile, CPU and memory before sending the prompt to its configured loopback backend. No automatic fallback or retry. It is remote placement of one request on one node, not split-model distributed inference. Backend offline/privacy and acceleration are unverified.

Read-only Linux PCI class hints and CPU package power (where readable on two samples) are reported independently of model execution. Missing counters remain unavailable; no estimated energy savings are claimed. The research lab adds explicitly labelled classical Bell/GHZ statevector sampling and discrete leaky integrate-and-fire neuron demonstrations. Neither uses physical quantum/neuromorphic hardware.

See [Beta 2 heterogeneous research guide](BETA2-HETEROGENEOUS.md) for setup, selection equations, validation and limitations.

### Beta 1 — trusted compute mesh (foundation)

Disabled by default. The local coordinator UI stays bound to 127.0.0.1. A separate `mesh_node.py` service accepts fixed resource-limited CPU trials (100–1000 ms); the Beta 2 extension can explicitly enable profiled model requests. It does not accept shell commands, arbitrary code or file access. All participating machines must be deliberately enrolled by their operator. No automatic network discovery, Internet endpoints, or wildcard bind. One active task per node, up to four explicitly configured nodes per coordinator, one dispatched job at a time. Nodes are selected by feasible duration, then measured CPU load, then node ID. Each proposed task fixes the destination certificate fingerprint and duration in the approved digest. The node independently rechecks CPU pressure before launch; no fallback or automatic retry. Reported remote measurements are trusted-node reports, not independently attested.

See [Beta 1 foundation and signed release deployment guide](BETA1-DEPLOYMENT.md) for certificate creation, configuration, isolation, limitations, and staging/rollback instructions.

### Alpha 3 — resilience and recovery

The CLI enables a local SQLite journal by default at `~/.local/state/quenne-nexus/gen2`. To use a different trusted private directory:

```sh
python3 server.py --state-dir "$HOME/.local/state/quenne-test"
```

Use `--volatile` to opt out of disk persistence. State directories must be owned by the operator and private (0700), with one running instance per directory; journal files are 0600. The research tool uses a local file lock, SQLite transactions, full synchronous mode and bounded logical retention (2,048 events; 256 recent checkpoints plus any live records). These are not encrypted or tamper-proof logs, and logical retention does not securely erase SQLite pages or backups.

- **Checkpoint recovery:** each successful journal transition writes a redacted event and job checkpoint transactionally. Only ID, operation category, state and timestamps are retained; no prompts, model names, results, approval digest or authorization token. On startup, previously PROPOSED, QUEUED, RUNNING or CANCEL_REQUESTED checkpoints become INTERRUPTED and are visible in the recovery panel. The runtime never reloads their parameters or replays their approvals. A new proposal and approval are required.
- **Fail closed:** if a journal read/write fails, admission and approval are blocked; if the RUNNING checkpoint cannot be recorded, execution does not start. Work already dispatched can finish, and its outcome may not have been recorded if storage failed. Investigate and restart; the program does not attempt to repair disks or delete a broken database. An unreadable journal blocks startup.
- **CPU subprocess:** approved trials launch a fixed trusted Python script with no shell, 2 s CPU limit, 256 MiB virtual address-space limit, disabled core/filesize output, 5 s parent wall timeout, and cancellation via child termination. Each trial gets a fresh process. This is fault containment for this workload, not isolation against malicious code; no cgroups, namespaces, seccomp, network filtering or arbitrary scripts.
- **Model circuit breaker:** after three consecutive backend job failures, execution is deferred for 30 s. A subsequent separately approved request can test recovery; successful inference resets the counter. No automatic retry or model substitution. Manual model inventory checks are independent. This is process-local and resets on restart.
- **Health dashboard:** worker status, journal health, interrupted checkpoint count and model cooldown; security audit and recent checkpoint list are authenticated like existing APIs.

### Optional configured model interface

Provision Ollama separately, verify its privacy and network settings, and select an exact installed model identifier:

```sh
python3 server.py --allow-model YOUR_INSTALLED_MODEL
```

Repeat the flag to allow multiple installed models. The adapter uses the fixed loopback endpoint 127.0.0.1:11434, with proxies disabled and no redirects. Model names must match the allowlist and installed inventory. A loopback endpoint alone does not establish that the model backend is offline, so do not send sensitive data unless the backend's behavior is independently verified. The Alpha does not automatically download models or select a remote provider. Manual selection is still available; adaptive routing is opt-in and uses the profiles described below.

### Adaptive workload planner (Alpha 2)

The dashboard can plan a bounded CPU trial from the measured CPU utilization, or choose one installed, explicitly allowlisted and profiled model. Adaptive planning creates a concrete proposal; it does not dispatch an inference or CPU trial until the operator approves the exact digest. The runtime checks pressure again immediately before execution. If conditions changed, the job fails without choosing an unapproved model or changing the approved duration. Manual Alpha 1 operations still exist and do not use these adaptive gates.

For adaptive CPU trials the conservative, experimental duration cap is:

| Observed utilization | Maximum trial |
|---|---:|
| 0–49.99% | 1000 ms |
| 50–74.99% | 250 ms |
| 75–89.99% | 100 ms |
| 90% or higher, unavailable | Defer |

The requested maximum is reduced to the cap when needed. For model routing, the maximum estimated model memory is reported available memory minus a reserve of the greater of 1 GiB and 20% of reported total memory. CPU at 90% or higher (or unknown) also defers adaptive inference. These are heuristics, not OS enforcement; the host memory readings may differ from container limits.

To enable model routing, create a local JSON file with exact installed model names and your own conservative memory estimates and relative quality ranks (1–5). For example, the following **fictional identifiers and illustrative estimates** are only a schema example; replace them with validated values, not universal recommendations:

```json
{
  "example-small:1": {"estimated_memory_mib": 2048, "quality_rank": 2},
  "example-large:1": {"estimated_memory_mib": 6144, "quality_rank": 5}
}
```

```sh
python3 server.py --allow-model YOUR_MODEL_1 --allow-model YOUR_MODEL_2 --model-profiles profiles.json
```

All profile identifiers must be explicitly allowlisted. Selection uses installed inventory, memory estimates and configured quality ranks. Fast chooses smallest estimated memory (not benchmarked latency); Quality chooses highest rank; Balanced minimizes estimated MiB minus 2048 times rank. Ties are deterministic. If no eligible model fits, the planner declines. It neither measures actual model speed/quality nor guarantees the model fits GPU memory. Backend privacy is still unverified.

## Architecture

```text
Local dashboard ── authenticated same-origin HTTP ── API server
                        │                              │
                        │                              ├─ read-only telemetry
                        │                              └─ typed proposal + SHA-256 digest
                        │                                           │
                        └──────── explicit operator approval ──────┘
                                                                     │
                                                     bounded FIFO job queue
                                                                     │
                                                      single worker + durable redacted audit
                                                       │              │
                                                 CPU trial      opt-in Ollama
```

| Component | Implemented |
|---|---|
| Telemetry | CPU utilization from counter deltas, memory, root filesystem, visible process count, load, uptime, readable thermal zones. Unsupported metrics report unavailable. |
| Runtime | One worker, up to four queued jobs, bounded proposal and retained job records. No shell execution or system configuration changes. |
| Policy | Strict typed capabilities; canonical SHA-256 proposal digest, 120-second expiry, one-time approval, explicit cancellation. |
| Inference | Exact allowlisted installed Ollama identifiers, manual or opt-in adaptive model selection, bounded prompt and response. |
| Adaptive plan | CPU-pressure duration cap; estimated-memory model filtering; concrete digest approval and fail-closed execution-time preflight. |
| Audit | Local SQLite redacted events and checkpoints by default; optional volatile mode, no raw prompts or response text. |
| Resilience | Restart interruption recovery, journal fail-closed admission, fixed resource-limited CPU subprocess, model circuit breaker, read-only monitor and optional bounded supervisor. |
| Interface | Local responsive web console; per-launch bearer token, host/origin checks, no external scripts. |

### Job lifecycle

PROPOSED → QUEUED → RUNNING → COMPLETED or FAILED. Proposals may EXPIRE or be CANCELLED. In-flight cancellation is cooperative; an Ollama request may continue at the backend until it returns. Cancelled queued entries can occupy slots until the worker drains them. CPU trials measure a short Python loop in a resource-limited subprocess, not a hardware benchmark or scheduler. On restart, prior active durable checkpoints are marked INTERRUPTED, never restored as executable jobs.

### API

All API calls require the local session bearer token. POST requires same-origin Origin and a JSON body.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/v2/status | Version and operating mode |
| GET | /api/v2/hardware | Read-only local PCI hints and package energy counter delta |
| GET | /api/v2/mesh | Configured nodes and last observed status (no network request) |
| POST | /api/v2/mesh/discover | Explicitly probe enrolled nodes (empty JSON object) |
| GET | /api/v2/telemetry | Read measured telemetry |
| GET | /api/v2/adaptive | Queue occupancy, current worker/proposal counts and configured profiles |
| POST | /api/v2/plan | Plan a concrete job with kind and request; returns job and review parameters |
| GET | /api/v2/models | Installed, explicitly allowlisted model names |
| GET | /api/v2/jobs | Job list, without results or parameters |
| POST | /api/v2/jobs | Propose an operation with operation and parameters |
| GET | /api/v2/jobs/{id} | Inspect state and result |
| POST | /api/v2/jobs/{id}/approve | Submit proposal digest |
| POST | /api/v2/jobs/{id}/cancel | Cancel with empty object |
| GET | /api/v2/audit | Redacted event list, with durable status |
| GET | /api/v2/watchdog | Bounded monitor samples, trend and fault advisories |
| POST | /api/v2/jobs/{id}/replan | Replace pending remote proposal with fresh approval required (empty object) |
| GET | /api/v2/health | Runtime health, journal status, worker and model cooldown |
| GET | /api/v2/checkpoints | Recent redacted durable state checkpoints (no replay) |

Plan request examples: kind mesh_model with request containing strategy and prompt (explicit dual opt-in); kind mesh_cpu with request containing milliseconds (explicitly enrolled nodes); kind cpu with request containing milliseconds; kind model with request containing strategy and prompt. The server generates the adaptive guard; clients cannot directly inject it into the standard proposal endpoint. The exact guard and parameters are included in the approved digest.

Operation parameters: model_benchmark takes only an exact allowlisted model string under the model key; quantum_demo accepts circuit bell or ghz, integer shots 1–4096 and integer seed 0–2147483647; neuromorphic_demo accepts integer steps 10–500 and drive 0–100. sample_telemetry takes an empty object; cpu_trial takes integer milliseconds (100–1000); model_chat takes model and prompt strings (1–4000 characters for prompt). Approval covers the exact typed operation and parameters. All other capability types are rejected.

## Verification

```sh
python3 -m unittest discover -s tests -v
# optional JavaScript syntax check
node --check web/app.js
python3 tests/supervisor_smoke.py
python3 tests/mesh_process_smoke.py
```

Tests cover missing telemetry, CPU delta and memory fixtures, policy rejection, one-time digest approval, expiry, capacity, cooperative cancellation, measured CPU execution, mock model inventory and response, audit redaction, HTTP authentication/origin checks, static asset isolation and API lifecycle. Alpha 2 adds 12 tests (26 GEN II total), including strategy ordering, resource pressure, changed-condition rejection without fallback, injected guard rejection, model mock execution, capacity status, and authenticated adaptive API lifecycle. Alpha 3 adds 12 tests (38 GEN II total) covering actual subprocess execution and cancellation, fresh-worker recovery, real abrupt-process checkpoint recovery, journal privacy/locking/retention, redaction, failed journal approval and execution gates, model circuit cooldown and authenticated recovery API. All 38 Alpha tests pass; Beta 1 adds 15 automated tests (53 GEN II total) covering real authenticated TLS, rejection of wrong pins and unenrolled clients, routing and approval, live CPU subprocess, replay and expiry rejection, changed pressure/no substitution, and Ed25519 signature verification, tamper/path traversal rejection and rollback. Beta 2 adds 12 tests (65 GEN II total) for real mutual-TLS remote inference transport with a mock model adapter, dual opt-in, model placement strategy and power ranking, fail-closed pressure/profile checks, prompt redaction, PCI/power fixtures, Bell/GHZ distributions, neuron behavior and typed approval. All 65 passed. Beta 3 adds 10 tests (75 GEN II total), covering bounded monitoring and missing samples, fault advisories, replacement proposal approval and rejection paths, fixed-prompt mock benchmark counters, and byte-identical source packaging. All 75 pass; five GEN I tests also pass. The actual supervisor process smoke confirms fresh credentials, durable interruption and no replay after an abrupt coordinator exit. A separate two-node CLI smoke ran independent loopback node processes and coordinator, authenticated them and completed an approved real CPU trial. This is not a physical multi-host or WAN deployment test. A separate real CLI server crash/restart smoke test verified persistent startup interruption recovery and no replay. JavaScript syntax and dashboard element IDs checked. Live Ollama integration is still unvalidated. Browser smoke test was attempted but Chromium was missing in the test environment. Optional repeatable browser check: install Playwright and its Chromium browser separately, then run `python3 tests/browser_smoke.py`; optionally set NEXUS_CHROMIUM to an installed executable. Browser test uses fixtures, not a real model.

## Known limitations and threat model

- Local single-operator research tool, not hardened or multiuser authentication. The bearer token grants all API operations; other processes or users with access to it are trusted. No TLS, persistent executable queue, full reboot/power-loss certification or formal security audit. Durable records are local, redacted checkpoints, not a cryptographic audit ledger.
- Jobs and output are retained in process memory, not encrypted storage. Redaction is limited to the audit/list interfaces; individual model results are visible to authorized clients. Restart clears in-memory job parameters and results; redacted journal events and checkpoints remain when enabled.
- Telemetry describes visible kernel/filesystem counters, which may reflect a host or namespace rather than the limits of a container. CPU percentage requires two samples. macOS lacks the Linux-specific sources.
- Default mode performs local measurements without calling Ollama. The optional adapter has per-socket timeouts and size limits, not a guarantee of backend resource consumption or absolute wall-clock deadline.
- Not yet bootable, no privileged process management, autonomous self-healing, split-model distributed inference, hardware accelerator execution, quantum/photonic computation, or formal isolation of untrusted jobs.

## Proposed engineering milestones

1. GEN II Alpha.2: implemented adaptive planning, model strategy, resource recheck, and optional browser test harness. Pending: run browser test on a functional Chromium installation, live installed-model validation, reproducible Linux VM build.
2. GEN II Alpha.3: implemented redacted durable journal, restart interruption recovery, resource-limited fixed CPU process and model circuit breaker. Pending: cgroup/namespace isolation, OS-level service deployment, power-loss tests and independent security review.
3. GEN II Beta.1: implemented limited authenticated remote CPU workload placement, opt-in explicit enrollment, signed release staging/selection and verified rollback. Pending: physical private-network validation, persistent node-side replay protection, signed packaging and service deployment/rollback, independent review.
4. GEN II Beta.2: remote single-node model placement with dual opt-in, hardware hints and power-aware heuristic, fixed classical quantum and neuron demonstrations. Pending: actual model/backend tests, GPU/accelerator execution, energy/performance experiments and physical multi-host tests.
5. GEN II Beta.3: read-only trend and fault advisory monitor, opt-in bounded coordinator restart, consent-based remote proposal replacement, fixed-prompt performance observation and reproducible user-space source archive. Pending: live model benchmarks, independent security review, boot/service installation and system-level resilience.
6. Next milestone: reproducible bootable Linux distribution prototype with isolated VM boot validation, no production readiness claim.
7. Research track: hardware capability discovery, heterogeneous accelerator adapters, quantum and neuromorphic simulation interfaces; validate before making any performance claim.

See the GEN I [technical whitepaper](../docs/QUENNE-NEXUS-OS-TECHNICAL-WHITEPAPER.md) and [engineering specifications](../docs/QUENNE-NEXUS-OS-ENGINEERING-SPECIFICATIONS.md) for the broader original research vision. This research beta implements only the subset documented above; no claim of conformance to all original specifications is made.

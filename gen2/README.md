# QUENNE NEXUS OS — GEN II Alpha

**Version:** 0.2.0-alpha.1 · **Status:** experimental local user-space prototype

GEN II moves from the GEN I concept console toward measured, policy-governed execution. It is not a bootable Linux distribution, kernel modification, production security product, or autonomous administrator. GEN I remains on the main branch.

## Quick start

Requirements: Python 3.9+ and a modern browser. Linux (physical or VM) is recommended for complete /proc and /sys telemetry. No Python packages, root access, or external AI service are required for the default mode.

From the repository root:

```sh
cd gen2
python3 server.py
```

Open http://127.0.0.1:8766 in a browser on that same machine. Copy the per-launch session token printed in the terminal, keeping it private; paste it into the local console. Select an operation, review the exact proposal and digest, and explicitly approve it. Stop the server with Ctrl+C. Do not expose the service via a tunnel, port forwarding, reverse proxy or public interface.

### Optional configured model interface

Provision Ollama separately, verify its privacy and network settings, and select an exact installed model identifier:

```sh
python3 server.py --allow-model YOUR_INSTALLED_MODEL
```

Repeat the flag to allow multiple installed models. The adapter uses the fixed loopback endpoint 127.0.0.1:11434, with proxies disabled and no redirects. Model names must match the allowlist and installed inventory. A loopback endpoint alone does not establish that the model backend is offline, so do not send sensitive data unless the backend's behavior is independently verified. The Alpha does not automatically download models or select a remote provider. Model routing is presently explicit selection, not autonomous optimization.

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
                                                      single worker + audit
                                                       │              │
                                                 CPU trial      opt-in Ollama
```

| Component | Implemented |
|---|---|
| Telemetry | CPU utilization from counter deltas, memory, root filesystem, visible process count, load, uptime, readable thermal zones. Unsupported metrics report unavailable. |
| Runtime | One worker, up to four queued jobs, bounded proposal and retained job records. No shell execution or system configuration changes. |
| Policy | Three strict capability types; canonical SHA-256 proposal digest, 120-second expiry, one-time approval, explicit cancellation. |
| Inference | Exact allowlisted installed Ollama identifiers, explicit model selection, bounded prompt and response; opt-in only. |
| Audit | In-memory redacted state-transition events, no raw prompts or response text in audit. |
| Interface | Local responsive web console; per-launch bearer token, host/origin checks, no external scripts. |

### Job lifecycle

PROPOSED → QUEUED → RUNNING → COMPLETED or FAILED. Proposals may EXPIRE or be CANCELLED. In-flight cancellation is cooperative; an Ollama request may continue at the backend until it returns. Cancelled queued entries can occupy slots until the worker drains them. CPU trials measure a short Python loop, not a hardware benchmark or scheduler.

### API

All API calls require the local session bearer token. POST requires same-origin Origin and a JSON body.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/v2/status | Version and operating mode |
| GET | /api/v2/telemetry | Read measured telemetry |
| GET | /api/v2/models | Installed, explicitly allowlisted model names |
| GET | /api/v2/jobs | Job list, without results or parameters |
| POST | /api/v2/jobs | Propose an operation with operation and parameters |
| GET | /api/v2/jobs/{id} | Inspect state and result |
| POST | /api/v2/jobs/{id}/approve | Submit proposal digest |
| POST | /api/v2/jobs/{id}/cancel | Cancel with empty object |
| GET | /api/v2/audit | Redacted volatile event list |

Operation parameters: sample_telemetry takes an empty object; cpu_trial takes integer milliseconds (100–1000); model_chat takes model and prompt strings (1–4000 characters for prompt). Approval covers the exact typed operation and parameters. All other capability types are rejected.

## Verification

```sh
python3 -m unittest discover -s tests -v
# optional JavaScript syntax check
node --check web/app.js
```

Tests cover missing telemetry, CPU delta and memory fixtures, policy rejection, one-time digest approval, expiry, capacity, cooperative cancellation, measured CPU execution, mock model inventory and response, audit redaction, HTTP authentication/origin checks, static asset isolation and API lifecycle. Live Ollama integration and browser end-to-end behavior have not been validated.

## Known limitations and threat model

- Local single-operator research tool, not hardened or multiuser authentication. The bearer token grants all API operations; other processes or users with access to it are trusted. No TLS, durable audit, persistent queue, reboot recovery or formal security audit.
- Jobs and output are retained in process memory, not encrypted storage. Redaction is limited to the audit/list interfaces; individual model results are visible to authorized clients. Restart clears records.
- Telemetry describes visible kernel/filesystem counters, which may reflect a host or namespace rather than the limits of a container. CPU percentage requires two samples. macOS lacks the Linux-specific sources.
- Default mode performs local measurements without calling Ollama. The optional adapter has per-socket timeouts and size limits, not a guarantee of backend resource consumption or absolute wall-clock deadline.
- Not yet bootable, no privileged process management, autonomous self-healing, distributed execution, hardware accelerator integration, quantum/photonic computation, or formal isolation of untrusted jobs.

## Proposed engineering milestones

1. GEN II Alpha.2: reproducible Linux VM test environment, automated browser tests, live installed-model validation and transparent model-selection strategy.
2. GEN II Alpha.3: cgroup-backed isolated execution with explicit resource budgets and durable audit, after threat modeling and fail-safe validation.
3. GEN II Beta: signed update/rollback and recovery testing, then authenticated peer scheduling in isolated test networks.
4. Research track: hardware capability discovery, heterogeneous accelerator adapters, quantum and neuromorphic simulation interfaces; validate before making any performance claim.

See the GEN I [technical whitepaper](../docs/QUENNE-NEXUS-OS-TECHNICAL-WHITEPAPER.md) and [engineering specifications](../docs/QUENNE-NEXUS-OS-ENGINEERING-SPECIFICATIONS.md) for the broader original research vision. This Alpha implements only the subset documented above; no claim of conformance to all original specifications is made.

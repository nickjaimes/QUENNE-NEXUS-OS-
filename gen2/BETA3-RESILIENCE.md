# GEN II Beta 3 — supervised resilient intelligence

**Version 0.2.0-beta.3 | Experimental Linux user-space runtime**

Beta 3 adds a bounded health monitor, supervised process recovery, operator-requested replanning of not-yet-approved remote proposals, a fixed-prompt local model benchmark interface, and reproducible source packaging. Existing local runtime and mesh security boundaries remain: no shell commands, arbitrary remote code, untrusted model output execution, automatic prompt forwarding, or privileged host changes.

## Monitor and fault advisories

The integrated read-only monitor samples CPU, memory and disk every two seconds with its own telemetry reader. Keeps the latest 60 samples in memory. Three consecutive samples at or above CPU/memory 85% or disk 90% produce a pressure warning. Four finite nondecreasing samples in at most 60 seconds yield a simple slope and a clamped 30-second linear extrapolation; predicted threshold crossing is an advisory, not a calibrated failure prediction. Missing samples produce no estimate; three consecutive exceptions yield a telemetry advisory. Worker stopped, journal fault and model cooldown are separately reported. The journal fail-closed gate remains in force. The monitor does not mutate resources, restart services or approve jobs automatically.

Authenticated endpoint GET /api/v2/watchdog and dashboard show the latest observations, trends and advisories. Trends are in memory and lack historical training, confidence intervals, or real-world prediction validation.

## Bounded coordinator supervisor (opt-in)

From gen2, use a private, durable state directory (created by the runtime with 0700 permissions):

```sh
python3 supervise.py --state-dir "$HOME/.local/state/quenne-nexus/gen2" --restarts 3
```

Optional --port, --allow-model (repeat), --model-profiles and --mesh-config work like server.py. The supervisor starts only the fixed coordinator entrypoint and inherits its local terminal output; it cannot dispatch arbitrary commands. Nonzero process exit permits up to three restarts with 1, 2, 4 second backoffs, then stops. Normal exit or Ctrl+C/SIGTERM stops the supervisor and its child. Each restart generates a fresh session token. Interrupted durable checkpoints are identified, not executed again. This is process-exit recovery only; live hangs and journal degradation are not automatically restarted, and an interrupted network task may still run on its remote node. No system service installation, boot persistence, or availability guarantee.

## Approval-preserving workload replanning

When a previously proposed remote CPU or model job is still PROPOSED, the local operator may request a different enrolled eligible node. The original proposal remains valid if no different node qualifies. On a successful request, the original is cancelled, the new proposal records the link to the original and has a new ID and digest. The selection is recalculated from current data, and a model may change; the prompt and strategy remain the original request. Review the replacement before approving. Prior approval cannot authorize it. If the original becomes approved, expired, or otherwise changes during discovery, replanning fails. No queued/running job migration, automatic replay, or fallback. The progress link is in-memory metadata; journal records redacted job transitions. Replan via POST /api/v2/jobs/{id}/replan with empty object.

## Model benchmark observation

The benchmark is an explicitly approved local allowlisted model job. It sends one fixed non-sensitive prompt (“List three colors separated by commas.”) to the configured loopback Ollama backend with requested 64-token limit, collects wall-clock seconds and optional backend-reported eval_count/eval_duration and derived tokens/s. It does not store the output text, and missing backend counters remain null. It uses the existing backend circuit breaker. Backend behavior, actual token limit, privacy and hardware are still unverified. A single observation is not a comparative model benchmark or speed/energy claim; live tests are pending. Operation model_benchmark takes only the exact model identifier.

## Reproducible source package

From gen2:

```sh
python3 package.py --output /path/to/quenne-nexus-gen2-beta3.tar.gz
```

This builds a deterministic source tar.gz: fixed allowlist, canonical JSON manifest, sorted files, normalized tar metadata and timestamp-zero gzip. Prints a SHA-256 checksum. It excludes runtime state, TLS keys/certs, model profiles, tokens and arbitrary files. The path must not already exist. Same source bytes and compressor implementation produce byte-identical packages. The packaged manifest is unsigned until a trusted release owner signs it per the Beta 1 guide. Do not trust an archive or checksum obtained from an untrusted channel; verify the expected hash independently. Extract only the known trusted package into a fresh private directory; run gen2/server.py or supervise.py from that directory on Linux with Python 3.9+. No root or Python package installation is needed for normal runtime. This is a portable user-space source package, not a distro installer, bootable ISO, signed production release, nor a running service rollback.

## Validation

Run python3 -m unittest discover -s tests -v, python3 tests/supervisor_smoke.py, python3 tests/mesh_process_smoke.py, and node --check web/app.js. All 75 GEN II automated tests and five GEN I tests passed, with actual supervisor and two-node loopback TLS process smoke tests passing. JavaScript syntax and dashboard IDs verified. Optional browser smoke still requires a functional Chromium installation. See the README for measured test counts and remaining limitations.

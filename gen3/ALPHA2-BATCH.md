# GEN III HYPERCORE Alpha 2 — authenticated bounded CPU batches

Version 0.3.0-alpha.2. Experimental, single-operator, opt-in local research. GEN II's stable-release certification is still pending.

The batch coordinator consumes only authenticated GEN II status responses from explicitly configured, private IPv4, certificate-pinned mutual-TLS endpoints. It selects one fixed 100–1000 ms CPU trial per eligible idle node, up to four nodes, from at most 16 requested descriptors. Priority is descending, then job identifier. A node must have fresh CPU telemetry, sufficient headroom (256 MiB after GEN II reserve) and a CPU pressure cap permitting the exact duration. No inferred telemetry, shortening, fallback or automatic discovery of external addresses.

The exact immutable proposal binds destination, certificate fingerprint, protocol, unique task identifier, duration, expiry and batch ID to a SHA-256 digest. A local operator must explicitly approve it within 30 seconds. Approval is one-use and in memory only; no persisted queue/replay. It re-probes enrolled nodes before dispatch and rejects changed pressure, memory, identity or expiry. Independently, the GEN II node verifies the coordinator pin, trial duration, replay ID, expiry and CPU pressure. Remote memory headroom is sampled by the coordinator, not a new hard memory enforcement guarantee.

Each selected node receives its child task concurrently; a failure does not retry or redirect other tasks. An already dispatched task may continue despite disconnect; transport or response errors are conservatively labelled outcome unknown, with no retry. The Python Batch.cancel method cancels a child only before dispatch and returns false after dispatch. It is not remote process termination. CLI interruption is not a reliable remote cancel. Batch/child timings are coordinator observations; node results are reports from trusted endpoints, not independent attestation.

## Lab operation

Follow the GEN II private TLS lab guide to create trusted test credentials and start enrolled loopback or isolated private nodes. Start with loopback. Keep the private config and keys outside the repo. The CLI makes a read-only warm-up discovery before the planning sample, so no work starts during telemetry collection. Do not publicly expose the nodes.

Create a local jobs.json file (example):

```json
[
  {"id":"trial-a","milliseconds":100,"priority":5},
  {"id":"trial-b","milliseconds":100,"priority":3}
]
```

From repository root:

```sh
python3 gen3/batch.py --mesh-config /private/lab/mesh.json --jobs /private/lab/jobs.json
```

Review the proposal, then type/paste its exact approval digest before expiry. No task is sent before this approval. Decline by closing the CLI or entering an incorrect digest. If a node is unavailable, the CPU samples are missing, or all trials cannot be placed, the unplaced jobs remain deferred and a fresh batch is needed. The program returns nonzero for incomplete, deferred or failed execution.

## Validation and limits

Run `python3 -m unittest discover -s gen3/tests -v`. Nine Alpha 2 tests plus eight Alpha 1 tests passed in local Debian/Linux. Two independent loopback TLS node-server threads ran real bounded CPU subprocesses; a test barrier verified overlapping runner entry, not a speed or energy improvement. Tests also cover digest mismatch/reuse, expiry, changed pressure, cancellation before dispatch, refusal to claim cancellation after dispatch, wrong certificate pin, deferred jobs, strict schema and no retry on unknown outcome.

Not implemented: distributed inference batches, cross-host orchestration validation, GPU/NPU execution, physical quantum/photonic/neuromorphic devices, persistent distributed consensus, production SLAs, and remote cancellation protocol. Live model inference and physical network security review remain outstanding.

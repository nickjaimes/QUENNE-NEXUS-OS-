# QUENNE NEXUS OS — GEN III HYPERCORE
## Beta 3 · Adaptive QUADRA-EDGE Fusion (v0.3.0-beta.3)

One fixed, approval-gated local signal pipeline passes actual numerical outputs from Binary to Photonic to Quantum to Neuromorphic. The contrast-aware route allocates bounded samples, steps and simulated qubits using a selected work-budget profile. See [the fusion guide](BETA3-ADAPTIVE-FUSION.md), [example](examples/adaptive-fusion.json), and [public web lab](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/).

## Beta 2 · Virtual QUADRA-EDGE Intelligence (v0.3.0-beta.2)

One bounded local control plane routes typed workloads to four executable CPU-hosted kernels. Binary matrix multiplication is native computation; quantum statevectors, optical interference and recurrent spiking networks are simulations. No additional packages are necessary. View the [Beta 2 guide](BETA2-VIRTUAL-QUADRA.md) and [four-engine example](examples/virtual-quadra.json). The separate remote mesh batch path below remains unchanged.

## Beta 1 · heterogeneous workloads (v0.3.0-beta.1)

The durable batch coordinator supports exact-model requests together with fixed CPU trials. Placement uses conservative resource limits, explicit inference opt-in, and optional measured package power or kernel device hints. See [Beta 1 heterogeneous workload guide](BETA1-HETEROGENEOUS.md).

## Alpha 3 · distributed resilience and recovery (v0.3.0-alpha.3)

The command-line batch coordinator now defaults to a private durable checkpoint journal, explicit fresh-approval replanning and recovery without replay. See [Alpha 3 resilience guide](ALPHA3-RESILIENCE.md).

## Alpha 2 · authenticated batch execution (v0.3.0-alpha.2)

Alpha 2 introduces separately reviewed, single-use CPU batches on the opt-in GEN II mesh. See [Alpha 2 batch execution guide](ALPHA2-BATCH.md). Alpha 1 advisory planning remains available below.

## Alpha 1 · experimental parallel planning foundation

GEN III research starts on a separate branch. GEN II production readiness is not asserted. Alpha 1 adds deterministic multi-job placement against up to four explicitly supplied node snapshots, with priority, CPU pressure, snapshot freshness, conservative memory reserves and declared operation capabilities. One task per node per proposed batch; unplaced tasks are explicitly deferred.

**No execution or network access**: this program accepts local JSON metadata only. It does not enroll, authenticate, contact or dispatch to nodes, forward prompts, run models, reserve resources, or verify accelerator hardware. Its output digest identifies a proposed plan, not an approval or signature. A later integration must bind verified GEN II node identities and fresh resource checks to separately approved operations. Never trust an arbitrary supplied snapshot.

Use Python 3.9+:

```sh
python3 gen3/hypercore.py --input /path/to/local-snapshots.json
python3 -m unittest discover -s gen3/tests -v
```

Input schema: root object with exactly nodes and jobs arrays. Nodes contain id, online, busy, observed_at (Unix seconds), cpu_percent (number or null), total_mib, available_mib, capabilities (cpu_trial and/or model_chat). Jobs contain id, kind, memory_mib (operator estimate) and priority (1–5). No credential, prompt, code, address or arbitrary command fields. Input is bounded at 64 KiB. Nodes must be online, idle, no more than 30 seconds old (no future stamps), CPU below 90%, with memory available after a reserve of 1 GiB or 20% of total, whichever is greater. Select lowest CPU, then smallest residual memory, then node ID; prioritize higher job priority, then job ID. This is a heuristic, not optimal scheduling or a throughput claim.

Next: authenticated snapshot adapter and one-time batch approval; per-child failure and cancellation policy; measured resource benchmarks; actual accelerator execution only with hardware and isolated test environments. No bootable OS or distributed inference claim.

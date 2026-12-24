# QUENNE NEXUS OS GEN II — Beta 2

**Heterogeneous Hybrid Intelligence · 0.2.0-beta.2**

## Scope

Experimental Linux user-space coordinator; no new kernel or bootable distribution. Beta 2 adds remote single-node model placement, read-only hardware hints and classical research simulations. It does not partition an LLM across machines, autonomously migrate jobs, drive GPU/TPU hardware, access cloud quantum computers, or implement a physical neuromorphic runtime.

## 1. Opt-in remote model placement

Follow the [Beta 1 trusted-node lab setup](BETA1-DEPLOYMENT.md) for the dedicated CA, unique node certificate/IP SAN, coordinator client identity and leaf fingerprints. Use test VMs or an isolated private network only. Do not reuse test keys or publish any private key. The existing CPU-only configuration remains valid.

To enable model requests on a node, independently provision a local Ollama backend and verify that the model is installed and its backend/privacy meet your requirements. Only the fixed loopback backend is contacted by this code; a localhost backend might itself forward data elsewhere. No offline guarantee is provided.

Make a local profile JSON file on that node. These names/values are fictional schema examples; replace with exact installed names and conservative estimates measured on the intended machine:

```json
{
  "example-small:1": {"estimated_memory_mib": 2048, "quality_rank": 2},
  "example-large:1": {"estimated_memory_mib": 6144, "quality_rank": 5}
}
```

From gen2, launch the previously enrolled node using its actual certificate paths and pin, adding repeated `--allow-model` flags and the profile file:

```sh
python3 mesh_node.py --id node-a --port 8777 \
  --ca /path/to/ca.crt --cert /path/to/node-a.crt --key /path/to/node-a.key \
  --coordinator-fingerprint REPLACE_WITH_ACTUAL_COORDINATOR_PIN \
  --allow-model YOUR_INSTALLED_MODEL --model-profiles /path/to/local-profiles.json
```

The coordinator still requires its own explicit permission. In its mesh JSON, add `"allow_inference": true` to the existing entry for the consenting node. The default is false. Node and coordinator may opt out independently. Start the coordinator with `python3 server.py --mesh-config /path/to/mesh.json`. Use the local dashboard's Discover enrolled nodes button, choose a model placement strategy, and enter non-sensitive test text. Review the exact approved node, certificate fingerprint, selected model, prompt, profile rank/memory estimate and digest. Only after explicit approval does the node receive the prompt.

### Placement and risk boundaries

The coordinator probes only enrolled nodes over mutually authenticated and certificate-pinned TLS. It considers only online, idle, opted-in nodes and installed profiled models, where measured reported CPU is below 90% and model estimate fits available memory minus the greater of 1024 MiB or 20% of reported total memory.

- Fast: smallest configured memory estimate, then highest quality rank (not measured speed).
- Quality: highest configured quality rank, then smallest estimate.
- Balanced: minimizes estimated MiB minus 2048 times quality rank.
- Energy: ranks by lowest observed CPU package power, then estimate/rank; nodes without a valid observed value are not eligible. This is only an idle/observed power proxy, not task energy, total device consumption or performance per watt.
- Remaining ties use lower CPU utilization, node ID and model ID.

The node rechecks exact configured profile, installation, CPU pressure and memory just before inference. Changed conditions reject the job rather than silently substituting a model or node. One active task per node; one coordinator worker; no automatic retry. Requests contain one prompt of 1–4000 characters with expiry and task ID; fixed adapter token request limit 512, response limited to 4096 characters for mesh transport. No arbitrary command, URL or file dispatch. The trusted coordinator's certificate authorizes the bounded service, not independently attested human action. Replay cache is in memory and resets at restart. A sent job may outlive a cancellation or transport failure; backend resource limits and total execution time are not guaranteed. Do not send secrets. Coordinating journal/list omit prompt text and inference result; authorized result inspection and proposal review contain their intended data; backend logging behavior is external.

## 2. Hardware and energy observations

GET /api/v2/hardware reports local logical CPUs, bounded PCI display-class (03) and processing-accelerator-class (12) vendor/device hints, and an optional observed CPU package power derived from readable top-level Intel/AMD RAPL package energy counters. The node discovery response contains a count of PCI candidates and reported package power.

Power calculation sums nonnegative energy deltas in microjoules, divides by one million and by elapsed monotonic seconds. Requires matching readable counter sets and 0.1–60 s sample interval; first sample, missing sources, reset/wrap or changed topology yields unavailable. PCI candidate hints do not prove that a device is a usable GPU, NPU, driver-backed accelerator, or accessible to the process; no hardware dispatch is performed. VM/container visibility may differ from physical hardware.

## 3. Classical research interfaces

Both typed operations enter the existing approval-bound queue. No arbitrary circuit/script accepted.

| Interface | Bounds | Result |
|---|---|---|
| quantum_demo | Bell (2 qubits) or GHZ (3), 1–4096 shots, seed 0–2147483647 | Classical statevector gate computation, exact probability map, seeded sampled bit counts |
| neuromorphic_demo | 10–500 discrete steps, drive 0–100 | Leaky integrate-and-fire recurrence V = 0.85 V + drive/100; spike at V ≥ 1 then reset to 0; spike count and step indices |

Bell and GHZ ideal states produce probability 0.5 at all-zero and all-one bit strings. The neuron model is deterministic and deliberately simple; no biological validation. The output explicitly identifies simulations, not physical quantum or neuromorphic hardware.

## 4. Testing and deployment limits

```sh
python3 -m unittest discover -s tests -v
python3 tests/mesh_process_smoke.py
node --check web/app.js
```

65 automated GEN II tests passed, including 12 new Beta 2 tests. Remote-model transport was validated over real TLS against two deliberately mocked model adapters, not a live LLM. PCI/power schemas were validated against synthetic Linux filesystem fixtures; actual physical GPU and energy capability tests remain pending. Bell/GHZ and neuron calculations were actually run, with known expected outcomes. The existing independent two-node process CPU smoke test is retained. Physical multi-host deployment, real Ollama inference, working browser end-to-end, persistent anti-replay and independent security assessment remain required before production use. No assertion of speedup or energy savings is made.

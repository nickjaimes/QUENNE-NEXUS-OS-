# GEN III Beta 3 — QUENNE Adaptive QUADRA-EDGE Fusion

**v0.3.0-beta.3 · QUENNE Research Institute · Nicolas E. Santiago**

This release replaces independent-only demonstration with an additional fixed, bounded four-engine dataflow. It preserves Beta 2 independent workloads and Beta 1 authenticated remote execution. The fusion pipeline is local and CPU-hosted; no physical accelerator, distributed fusion, autonomous training or measured energy savings is asserted.

## Run
```sh
python3 gen3/fusion.py --input gen3/examples/adaptive-fusion.json
python3 -m unittest discover -s gen3/tests -v
```

Review the exact inputs and policy and type the one-time proposal digest within 60 seconds. An expired approval, failed stage or exception stops the run without fallback or retry. Approval binds fixed policy and inputs, not an arbitrary graph; local process memory is not durable, and the digest is not an identity signature or sandbox. The CLI accepts at most 64 KiB and four exact fields: signal_a and signal_b integers 0–100, profile economy/balanced/detail, seed integer 0–2147483647.

## Actual data transfers

1. **Binary**: exact integer weighted matrix product with weights [3,1] and [1,3]; divide by 4 and round half up. The two normalized outputs become complex field milli-amplitudes (times 10).
2. **Photonic**: ideal two-port lossless mixing with phase zero; the output port B intensity fraction determines the angle of the next stage, rounded to an integer degree as 2 asin(sqrt(fraction)). No optical measurement is implied.
3. **Quantum**: simulated Ry and controlled-X entanglement circuit; theoretical all-ones probability, not sample counts, splits the maximum filtered signal strength into two integer drives. Seeded samples are informative outputs, not control decisions.
4. **Neuromorphic**: discrete LIF network with leak .85, threshold 1, two neurons and a one-step delayed excitatory synapse from A to B (weight 80). Output is spike counts/steps. Zero input produces zero spike counts.

A deterministic policy uses the absolute difference of the filtered pair. Contrast below 25 selects half the budget for shots and steps, 2 qubits and 45° optical mixing. Contrast >=25 uses the full budget and 30° mixing. The profiles cap work units:
| Profile | Shots | Steps | Qubits |
| --- | ---: | ---: | ---: |
| Economy | 256 | 40 | 2 |
| Balanced | 1024 | 100 | 3 |
| Detail | 4096 | 250 | 5 |

The threshold and profiles are design choices, not optimized resource allocation or learning. Timings are local wall-clock observations; comparisons across hardware and energy estimates are not verified. No physical signal or health/safety decision is inferred.

## Browser edition

[Public lab](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/) adds editable signals, budget selection, route, per-stage outputs and timings, JSON export, and preserves individual engine experimentation. It uses a JavaScript implementation of the same fixed mathematical policy. Its two-column integer product has an unused zero column to work with the existing 2×2 browser kernel. The browser seeded sampler differs from Python, and wall timings differ; theoretical transfers and spike counts are expected to agree for the supplied cross-runtime fixtures. Browser clicks are explicit consent for local bounded computations, not a cryptographic approval or remote dispatch.

## Future work
Integrate the capability registry into consent-gated distributed scheduling, add persistent redacted checkpoints, benchmark larger workloads, and validate physical hardware adapters independently.

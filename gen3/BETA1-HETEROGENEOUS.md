# GEN III HYPERCORE — Beta 1: Heterogeneous Intelligence
**Version:** 0.3.0-beta.1 · Experimental Linux user-space research

## What changed

One HYPERCORE proposal can now contain bounded CPU trials and independent exact-model chat requests. The existing certificate-pinned, mutual-TLS mesh remains the transport. Each node may receive at most one approved workload per batch; up to four nodes and 16 job descriptors are supported. Higher priorities are placed first, then job ID. Work is not split across devices: this is independent workload distribution, not distributed model sharding.

Use the existing private GEN II mesh enrollment and node configuration (see [deployment guide](../gen2/BETA1-DEPLOYMENT.md) and [heterogeneous guide](../gen2/BETA2-HETEROGENEOUS.md)). Both the coordinator and the node must opt in to inference, with an exact allowed installed model and declared profile. No model is downloaded or selected automatically.

Example local jobs JSON (replace the example model with an enrolled exact name):

```json
[
  {"id":"cpu-check","milliseconds":200,"priority":3},
  {"id":"assistant-check","kind":"model_chat","model":"local:1","prompt":"Explain a binary search in one sentence.","priority":5,"strategy":"balanced"}
]
```

```sh
python3 gen3/batch.py --mesh-config /private/mesh.json --jobs /private/jobs.json
python3 gen3/batch.py --status
python3 -m unittest discover -s gen3/tests -v
```

The displayed proposal contains the exact model and prompt, selected identity and task UUID, profile, resource observations and digest. Review it before typing the full digest within 30 seconds or explicitly replan. Do not put secrets in prompts: the jobs file, console output, terminal logs, remote node and backend may expose content. The SQLite journal itself stores job IDs, node IDs, checkpoints and timestamps, not prompt/model text or replies. Model prompts and responses are not intentionally persisted by the batch coordinator; backend retention and offline behavior are unverified.

## Placement strategies

| Strategy | Eligible node requirements | Ranking |
| --- | --- | --- |
| balanced | Fresh idle enrolled node, CPU below 90%, exact opted-in model and sufficient declared memory after reserve | Lowest CPU pressure, then smallest remaining memory, then node ID |
| energy | Same plus available CPU package power measurement | Lowest observed package watts, then CPU pressure, memory, ID |
| gpu_hint | Same baseline plus Linux DRM render candidate | Same as balanced |
| accelerator_hint | Same baseline plus Linux compute accelerator class candidate | Same as balanced |

Reserve is at least 1 GiB or 20% of physical memory, whichever is greater. The model profile is an estimate rather than a memory guarantee. Missing required measurements defer work; no fabrication or accelerator fallback. Older nodes lacking the optional hint field still support balanced/energy placement if other requirements hold. The logged hint is not a verified GPU, NPU, runtime, device binding, or evidence of acceleration. CPU package power is not model energy, system power, or a savings claim.

Fresh preflight rechecks consent, identity, idle/pressure, memory, exact model profile and required hint or power availability. A changed condition requiring rejection never triggers automatic reassignment. The remote node separately validates its current model and resources before execution. A single approval is consumed once. Durable intent is committed before dispatch; an ambiguous outcome is recorded without retry or replay. Review [Alpha 3 recovery](ALPHA3-RESILIENCE.md).

## QUADRA-EDGE alignment

Binary and model requests are integrated into the governed batch transport. Existing GEN II bounded classical quantum and neuromorphic demonstrations and photonic/device discovery remain separate research features; this version does not execute a unified four-layer distributed batch. Physical quantum, photonic, GPU and NPU execution, real inference and multi-host throughput require future hardware evidence. This is not a bootable OS or production certification.

## Validation

Tests exercise a real loopback mutual-TLS network, strict certificate validation, fixed CPU subprocess execution, a fake model adapter, strategy placement, missing/invalid hints, exact model and dual consent, profile / resource changes, and the private checkpoint journal. No live Ollama runtime or physical accelerator is asserted.

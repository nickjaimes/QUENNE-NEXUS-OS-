# GEN III HYPERCORE — Beta 2: Virtual QUADRA-EDGE Intelligence

**Version 0.3.0-beta.2 · QUENNE Research Institute · Founder: Nicolas E. Santiago**

## Objective

Build and test four computational models on existing CPU hardware before investing in specialized processors. This release integrates four typed numerical kernels behind an explicit local approval gate. It uses the Python standard library, not third-party circuit simulators or hardware SDKs. It does not claim physical quantum, photonic, or neuromorphic hardware, a GPU/NPU execution path, physical acceleration, or production OS certification.

## Architecture

```text
Local workload JSON --> Strict typed validation --> Priority-ordered proposal
                              --> One-time approval digest
                              --> Local sequential control plane
                                   |-- Binary: exact integer matrix product
                                   |-- Quantum: statevector and seeded sampling
                                   |-- Photonic: coherent complex-field optical mesh
                                   |-- Neuromorphic: recurrent spiking neuron network
                              --> Per-job result, timing and engine summary
```

The operation registry is the first software backend interface. Each operation names its intended engine and actual CPU execution mode. The controller never forwards arbitrary programs or silently selects another backend. A future adapter must be separately validated, configured and approved; no automatically installed packages or network calls.

## Run it locally

Python 3.9+ is sufficient for the standalone virtual runtime. From the repository root:

```sh
python3 gen3/virtual_quadra.py --capabilities
python3 gen3/virtual_quadra.py --jobs gen3/examples/virtual-quadra.json
python3 -m unittest discover -s gen3/tests -v
```

The example executes one job per engine after you review the full proposal and type its entire approval digest within 60 seconds. This is a single-process interactive approval, not an identity signature, persistent authorization, or access-control boundary against arbitrary Python callers. The JSON input is limited to 64 KiB by the CLI. Treat user IDs, parameters, and outputs as potentially sensitive: console output is visible to terminal logging.

## Engine operation contracts

All job objects have exactly id, operation, priority (integer 1–5), and parameters. IDs are unique and contain at most 32 ASCII alphanumeric, underscore or hyphen characters (first must be alphanumeric). Accept 1–16 jobs. Higher priority comes first; ties use ID.

| Operation | Accepted parameters | Computation |
| --- | --- | --- |
| binary.matmul | left and right rectangular integer matrices up to 16×16, entries −10000..10000 | Exact signed integer product with scalar-product count. |
| quantum.entangle | qubits 2–5, angle_deg 0–180, shots 1–4096, seed 0..2³¹−1 | Ry on first qubit and controlled-X to each other qubit; Born probabilities and deterministic seeded sampling. |
| photonic.interferometer | inputs 2–8 complex (real, imaginary) pairs in milli-amplitude units, each −1000..1000; stages 1–32, each with distinct a,b channel indices, mix_deg 0–90 and phase_deg −180..180 | Ideal lossless pairwise coherent optical mixing; complex output fields, normalized intensities and power residual. |
| neuromorphic.spiking_network | drives 1–8 integers 0–100, square weights matrix of matching size (−100..100), steps 10–500 | Synchronous discrete leaky integrate-and-fire network, one-step delayed synapses, fixed leak .85, threshold 1, reset 0, nonnegative voltage. |

Only integer descriptor inputs are accepted (booleans excluded). The optical model uses a relative phase followed by a real two-port rotation, repeated over selected mode pairs. It computes ideal interference, not fabricated optical measurements: no device loss, noise, wavelength dispersion, fabrication tolerance, or hardware timing. The randomized quantum counts are classical samples rather than measurements from physical qubits. The neuron network has fixed weights and is not a trained or learning model.

## Acceptance example

| Engine | Expected numerical result |
| --- | --- |
| Binary | [[19,22],[43,50]] |
| Quantum | Probabilities 0.5 each at 000 and 111; all 1024 samples in those states |
| Photonic | Unit input power; two output intensities of 0.5; zero residual within numerical tolerance |
| Neuromorphic | 20 spikes on driven neuron and 19 on its delayed downstream neuron |

The test suite also checks unequal quantum probabilities, optical constructive and destructive interference, conservation through multiple optical stages, recurrent inhibition, and malformed input rejection. Timings are observed local wall durations; no claim of speedup or comparative energy savings is made.

## Governance and limits

- Exact validated parameters, intended engine, actual backend, unique proposal ID and expiration are included in the digest.
- A wrong, different, expired or already used approval cannot dispatch work. Mutations to caller objects after proposal do not change approved work.
- Serialized control-plane state prevents double execution; independent local jobs run sequentially in priority order. Cancellation is supported before execution; an active mathematical kernel is not forcibly interrupted.
- Once a kernel fails, remaining uncancelled jobs do not run. If the approval window expires mid-batch, later jobs cannot start. There is no automatic retry.
- State and results are process-local, not durable. A process exit discards the session; no replay or restart resumption is implemented for these local pure computations.
- The Beta 1 authenticated remote batch coordinator remains a separate path with its own durable journal and approval. This release does not run virtual kernels remotely or federate them with remote model inference.
- Resource safety relies on fixed numerical bounds and a small workload cap, not a general sandbox or CPU/memory admission controller. Python callers can invoke pure kernels directly; this is intentional for testing, not a security boundary.

## Next research gates

Expose this operation registry through capability negotiation, resource measurements, independently tested accelerator adapters, and explicit consent. Then extend the existing mesh with an approval-bound remote virtual-kernel protocol, durable state and failure policy. Real hardware integration requires backend-specific tests with measured device evidence and workloads; it must not be relabeled from software simulation.

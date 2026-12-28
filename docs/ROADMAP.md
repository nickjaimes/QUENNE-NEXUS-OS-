# Development Roadmap

## GEN I — Foundation (v0.1.0)
- [x] Original responsive twelve-module browser research console.
- [x] Loopback local Linux runtime and read-only telemetry.
- [x] Local Ollama discovery and chat integration implemented.
- [x] Browser workspace checkpoint and audit features.
- [x] Encrypted local vault and restricted command router.
- [x] Research simulations and calculators.
- [ ] Verify live Ollama inference on the target machine.
- [ ] Expand browser end-to-end testing; conduct security review and document limitations.

## GEN II — Intelligence
- Package and test on supported Fedora and Ubuntu releases.
- Implement authenticated, read-only telemetry and permissions-gated local AI tools.
- Prototype workload scheduling policy using safe user-space controls and benchmark against Linux defaults.
- Evaluate atomic updates and recovery in a dedicated virtual machine; do not alter production hosts.
- Add CI, dependency and security review.

### GEN II Beta 4 release readiness
- [x] Typed approval-gated sequential QUADRA research suite (measured CPU, three classical demonstrations).
- [x] Read-only kernel accelerator discovery hints.
- [x] Local Debian unit tests and process smoke tests.
- [ ] Ubuntu/Fedora container CI and target-host VM validation.
- [ ] Chromium browser E2E.
- [ ] Live Ollama and actual accelerator execution.
- [ ] Physical multi-host test and independent security review.
- [ ] Stable release decision after validation.

## GEN III — Hypercore
- Authenticated distributed node registry and workload dispatch in a lab.
- GPU/NPU support and reproducible benchmark harness.
- Document network threat model and fault recovery.
- Prototype a Linux distribution image only after VM validation.

## GEN IV — Quantum
- General quantum simulator with validated circuit semantics.
- External hardware provider integrations, photonic accelerator evaluation and neuromorphic experiments.
- Clearly separate measured hardware results from forecasts and simulated results.

Progress is gated by test evidence, hardware availability and security review; no future milestone is represented as complete.

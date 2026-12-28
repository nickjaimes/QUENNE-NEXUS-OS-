# GEN II Beta 4 — QUADRA integration & validation

Experimental Linux user-space research prototype. Not a standalone OS or physical hybrid accelerator.

The authenticated `quadra_demo` operation runs four fixed stages sequentially after explicit approval of the complete typed parameter digest. Binary uses the existing bounded CPU subprocess; quantum samples a classical Bell circuit; photonic computes an assumed optical link budget; neuromorphic simulates the existing leaky integrate-and-fire neuron. Cancellation is checked between stages and in the CPU worker. No model, remote node, GPU, quantum or optical hardware is invoked. No speedup is claimed.

Photonic: received dBm = transmit dBm − length km × attenuation dB/km − fixed losses dB. Margin = received dBm − receiver sensitivity dBm. This is an illustrative budget only; it does not predict latency, actual throughput or bit error rate.

The hardware endpoint includes read-only Linux DRM card/render and accelerator class hints (bounded names, no device opens). PCI and kernel hints may refer to the same device; do not sum them as physical device counts. Their presence does not validate acceleration, drivers or NPU functionality.

## Validation instructions

From the repository root:

```sh
python3 -m unittest discover -s tests -v
cd gen2
python3 -m unittest discover -s tests -v
python3 tests/supervisor_smoke.py
python3 tests/mesh_process_smoke.py
node --check web/app.js
python3 tests/browser_smoke.py
```

Browser smoke requires working Playwright Chromium, installed separately. The CI workflow exercises the Ubuntu/Fedora container environments and a Chromium job; container passes are not boot/VM certification. Live Ollama remains opt-in: start your previously provisioned local model, launch the runtime with `--allow-model EXACT_INSTALLED_MODEL`, and explicitly approve the fixed-prompt benchmark. No automatic model or provider downloads and no claim of offline backend privacy.

Stable release remains gated on target-machine Fedora/Ubuntu VM or physical tests, live Ollama, actual hardware execution, physical multi-host deployment and independent security review. Results must distinguish fixture tests from actual measurements.

## Recorded Beta 4 local evidence — 2026-12-28

- Debian 13 execution environment, Python 3.12: 81 GEN II automated tests and five GEN I tests passed.
- Real supervised restart and independent two-node loopback mutual-TLS process smoke tests passed.
- JavaScript syntax check passed.
- Browser smoke was attempted but could not launch: Chromium executable missing. CI browser result pending.
- Live Ollama, Ubuntu/Fedora target hosts, physical multi-host, accelerator execution and security audit remain unverified.

## Release-readiness follow-up

The first GitHub Actions run (52267765837) passed Ubuntu 24.04, including unit and process tests. Fedora 43 failed authenticated mesh tests; the browser job failed installing Playwright on Ubuntu 26.04 before running the browser test. The follow-up makes the test CA and leaves explicit strict X.509 extensions and validates both certificate roles with OpenSSL strict mode; test mesh connections additionally enable strict verification. The deployment guide now uses those extensions. No TLS verification was disabled. The CI host is pinned to Ubuntu 24.04 rather than the changing latest image. New CI results are required before declaring these regressions fixed on the affected platforms.

For a real target machine, use the local evidence command in the gen2 directory:

```sh
python3 validate_target.py --run
# Only if Ollama is provisioned locally and you authorize the fixed benchmark:
python3 validate_target.py --run --model EXACT_INSTALLED_MODEL --approve-model
```

The command explicitly approves a bounded CPU trial and optionally one fixed non-sensitive benchmark prompt. It emits JSON to stdout; no model is downloaded and no cloud service is selected. It does not attest backend privacy, accelerator execution, target VM/boot certification or a stable release. Review the report locally before sharing; kernel/architecture and candidate hardware IDs may be visible. Failures return nonzero. A local model test is not a physical accelerator test.

Follow-up local evidence (Debian 13): 85 GEN II and five GEN I tests passed; strict certificate role checks, supervisor restart and two-node TLS process smoke passed. The target evidence command completed a real CPU trial; the model was not requested. Fedora and browser retests remain pending.

## CI retest and responsive layout follow-up

GitHub Actions run 52271478654 passed both Ubuntu 24.04 and Fedora 43 container jobs (85 GEN II and five GEN I tests, process smoke and target CPU evidence). The Chromium installation succeeded and the interactive smoke reached the final mobile-width assertion after CPU, fixture-model and QUADRA workload flows, where it failed due to horizontal overflow at 390 px. Responsive grid track sizing, wrapping, flexible header and controls have been revised; the browser check now covers 768, 390 and 320 px with diagnostic details if overflow remains. New CI evidence is required to verify the fix. Live model and physical hardware validation are unchanged.

### Verified CI result

GitHub Actions run 52272013178 passed all three jobs (Ubuntu 24.04, Fedora 43 and Chromium browser E2E, including 768/390/320 px responsive checks) at commit ea516c8dfa7e93c9435069926239a00e9c8dc580. This verifies the prior two CI regressions are resolved. Container validation does not certify physical targets, live Ollama or hardware acceleration. Stable release still requires the outstanding target and security gates.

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

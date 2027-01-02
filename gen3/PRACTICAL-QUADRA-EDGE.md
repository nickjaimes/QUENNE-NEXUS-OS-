# QUENNE QUADRA-EDGE Intelligence — practical workload pilot v1.0
2 January 2027 JST · QUENNE Research Institute · GEN III parallel research track

The existing CPU-hosted virtual engines now serve bounded numerical applications
and a reproducible benchmark harness. This does **not** alter the Phase IX ISO,
physical qualification gate, or begin Phase X.

## Use with your own data
From the development branch, save a JSON document (16 KiB maximum):
```json
{"pairs":[[100,100],[800,0]],"angles_deg":[30,90,150],"drives":[0,45,80]}
```
Run:
```sh
python3 gen3/practical_benchmarks.py --input input.json
```
Each vector must have 1–16 entries; paired channels are 0–1000 integer milli-amplitudes,
angles 0–180 degrees, and drives 0–100. The output includes smoothed channels,
ideal differential intensity, theoretical and sampled probabilities (4096 seeded classical samples per angle),
and sustained event detection (30 spikes in 100 discrete steps). This is explicit
local opt-in pure computation; no system commands, sensor access, network activity,
or automated decisions. Inputs are not calibrated to real sensors.

## Reproduce benchmarks
```sh
python3 -m unittest discover -s gen3 -p test_practical_benchmarks.py -v
python3 gen3/practical_benchmarks.py --output my-benchmark.json
```
The output path must not already exist. The committed
[measured report](practical-benchmark-results.json) was run in the Linux x86-64 development
executor using Python 3.12.16. 7 local unit tests passed. Each of five workloads
has eight synthetic cases, 3 warmup batches, 31 measured batches; median and nearest-rank
p95 are milliseconds per whole batch. Raw samples and SHA-256 of the exact
source files are retained. No CI timing or hardware measurement is asserted.

| Workload | Quality acceptance criterion | Reference |
|---|---|---|
| Binary weighted smoothing | exact 16 integer outputs | scalar weighted sums |
| Photonic balanced mesh | dark-port intensity and conservation error < 1e-10 | analytic differential intensity |
| Quantum scenario sampling | theoretical probability error < 1e-10; sampled fraction error < 0.04 | exact sine-squared probability |
| Neuromorphic sustained event | exact spike counts and 8/8 predeclared fixture labels | scalar geometric crossing |
| Four-engine fusion | low and high contrast cases; bounded work units; numerical invariants | full work-unit caps (not timed) |

Reference timings are provided to avoid implying advantage without comparison.
The optical/quantum/neuron references do less or more specialized work; no speedup
comparison is valid for those. The binary scalar reference computes the same output,
without general-purpose validation. The fusion pilot spends 5,120/8,192 shots and
500/800 steps (37.5% fewer requested units than full caps), without claiming energy
saving or an equivalent-accuracy performance improvement.

## Boundaries and next gates
Synthetic pilot, not a field benchmark. No physical QPU, optical processor,
neuromorphic chip, training, energy measurement, or accelerator speed advantage.
Measured wall timings are specific to this executor and vary between runs.
Next: consented representative datasets, calibrated inputs, held-out validation,
performance profiles on independent devices and comparable end-to-end alternatives.

# QUENNE QUADRA-EDGE Multi-Workload Intelligence & Adaptive Performance Learning
3 January 2027 JST · research pilot v1.0 · GEN III parallel track

## What is implemented
A correctness-gated local performance learner for four bounded numerical tasks:
paired weighted smoothing (binary), ideal dark-port differential intensity
(photonic), theoretical circuit scenario probability (quantum), and constant-drive
spike count (neuromorphic). Each has two eligible CPU-backed implementations:
the existing general-purpose QUADRA engine and a direct specialized CPU formula
for the same requested numerical output. The latter does not reproduce full
internal state, optical fields, random samples or neuron trajectories.
The probability output is theoretical only, not a sampled distribution.

Eight contexts combine four tasks with 4 and 16 input cases. Nine different
synthetic calibration batches per context/method, alternating candidate order,
and one warm execution before each timing update, feed an exponential moving
average (EWMA, alpha 0.35). One failed numeric oracle check excludes a candidate;
at least nine observations are required. The fastest qualified EWMA becomes the
frozen route, before evaluating a distinct held-out synthetic batch per context.
The independent oracle uses rational arithmetic, cosine identity or decimal
neuron recurrence. Exact result equality for smoothing and spike counts;
absolute error <=1e-10 for optical intensity and probability.

Evaluation uses 3 warmups, 21 measured wall-time repetitions per candidate
and context; median and nearest-rank p95. Both paths include bounded input
validation, dispatch and requested result. Oracle, calibration, profile load
and runtime integrity checks are outside reported timings. No end-to-end
speedup, power measurement or specialized hardware comparison is asserted.

## Evidence
[Measured receipt](multiworkload-results.json) includes per-context actual
timings for both candidates, quality checks, source and evaluation hashes.
[Frozen profile](multiworkload-profile.json) includes 144 calibration timing
observations, EWMA histories/summaries, all eight selected routes and integrity
digest (not authentication). The separate fixtures have no identical batch
hashes, though individual values can overlap. All 16 candidate quality checks
passed; all eight frozen selected outputs passed. Seven selections chose
specialized CPU arithmetic, one selected the general binary engine. The
learner can select a non-fastest route on the held-out batch (timing noise);
no guarantee of optimality. All computations were conventional CPU in one
Linux x86-64 development executor. This is an EWMA heuristic, not autonomous
learning or general-purpose intelligence. Prior real-world digits results are
retained separately; these are synthetic numerical workloads.

## Reproduce and use
No third-party packages required (Python 3.9+).
```sh
python3 -m unittest discover -s gen3 -p test_multiworkload_intelligence.py -v
python3 gen3/multiworkload_intelligence.py --output my-report.json --output-profile my-profile.json
```
To run the saved route, create a JSON file of exactly 4 or 16 inputs, e.g.
`[0,60,90,180]` for the probability task. Then:
```sh
python3 gen3/multiworkload_intelligence.py --profile my-profile.json --task probability --input input.json
```
Tasks: smoothing and optical_difference accept pairs of integers 0–1000;
probability accepts integer angles 0–180; sustained_event accepts integer
drives 0–100 with fixed 100 steps. Profile checks source hashes, integrity
digest, allowed contexts and methods; runtime independently checks numerical
output before returning it, and fails closed on a mismatch. Profile hashes
are not signatures, trusted device attestations or access control. Output
files must not already exist.

## Release boundary
Only this development executor measured. Calibrate again on an independent
device with matching source, and test repeat sessions before making performance
claims. This work changes neither the Phase IX ISO nor physical hardware
validation, and does not advance Phase X. Next: introduce independent practical
datasets, comparable end-to-end cost including quality gates, uncertainty around
timings, and governed recalibration/rollback.

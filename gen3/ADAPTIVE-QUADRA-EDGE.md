# QUENNE QUADRA-EDGE Adaptive Feature Optimization & Engine Selection v1.0
3 January 2027 JST · GEN III parallel research track

## Experimental design
The earlier digits pilot used a fixed four-engine feature fusion. This version
evaluates candidate representations and confidence-based cascades using only a
new inner validation split of the original training set. The earlier held-out
359 records were previously examined and are **not fresh independent evidence**.
The fit partition has 1,079 images; validation has 359; historical holdout has 359.

Supervised Fisher feature rank (between-class/within-class pixel variance) is
computed on the fit partition only. Candidate policies use raw 64 pixels, top
16/32/48 ranked pixels, binary, photonic, quantum, neuromorphic, fixed fusion,
and raw + binary features. All use nearest-class centroids fitted on the same
fit records. Cascades consider a low-dimensional first stage and a second
candidate on low-margin decisions. The margin is a relative squared-distance
gap, not a calibrated probability. A cascade can choose a fewer-feature
second candidate; it is not guaranteed to be more accurate.

Selection evaluates only the inner validation set and admits policies within
1 percentage point of raw baseline validation accuracy; it minimizes a measured
validation cost estimate (base median plus fallback fraction × fallback median).
Degenerate cascades (always/never fallback) are excluded. The selected policy
is locked before computing results on the historical holdout. A static solution
is allowed, rather than forcing quantum, photonic or neuromorphic computation.
This is a validation-driven policy, not continual learning.

## Recorded results
See [raw receipt](adaptive-feature-results.json) for all 199 trials, ranked
features, confusion matrices, prediction hashes, timing samples and source hashes.
Final selected policy: top 32 ranked pixels only; 328/359 validation correct.
The best eligible nondegenerate cascade was raw32 → raw16 (margin below 0.02);
7/359 holdout decisions used the second model.

On the historical holdout, same fit partition:
- raw baseline: 317/359 (88.30%), median 8.710245 ms per 64 cases.
- fixed four-engine fusion: 288/359 (80.22%), median 36.586709 ms.
- selected raw32: 314/359 (87.47%), median 4.196629 ms.
- optional cascade: 314/359 (87.47%), median 4.613027 ms.

The selected route halved feature dimension and reduced observed median decision
latency by about 51.8% relative to its same-fit raw baseline, at a cost of three
additional errors (0.84 percentage points). It did not improve accuracy or
prove statistical noninferiority. The binary CPU was the actual execution
backend; specialized virtual candidates were evaluated but not selected.
An earlier development run favored a cascade; timings and selections may vary
with executor load. Do not equate calculated validation cost with energy.
No external, writer-disjoint, fresh holdout, or cross-hardware confirmation.

Timing: 3 warmups, 15 measured batches of the same first 64 records; wall time
for feature extraction and centroid margin decisions; training excluded.
Nearest-rank p95 is the maximum with 15 samples. No real accelerator testing.

## Reproduce and run
Use an isolated Python environment with scikit-learn 1.8.0.
```sh
python -m unittest discover -s gen3 -p test_adaptive_feature_benchmark.py -v
python gen3/adaptive_feature_benchmark.py --output my-adaptive-report.json --output-model my-adaptive-model.json
python gen3/adaptive_feature_benchmark.py --model gen3/adaptive-feature-model.json --predict my-images.json
```
Input is a JSON list of 1–64 images, each a flat 64-element array of integer
pixels 0–16, row-major. Output is a label and executed route. The frozen model
contains only fitted centroids, rank and policy, plus source hashes and an
integrity digest (not authentication). The CLI checks model shape, source hashes,
digest and bounded inputs. Inputs are local; no network, arbitrary execution,
or native hardware access. Output files must not already exist.
The frozen model uses the selected route from the recorded run.

## Operational boundary
This research track does not modify the Phase IX ISO, certify physical hardware,
or advance Phase X. Next: evaluate fixed policy on new consented/independent data,
use repeated multi-host measurements, and compare stronger classical baselines.

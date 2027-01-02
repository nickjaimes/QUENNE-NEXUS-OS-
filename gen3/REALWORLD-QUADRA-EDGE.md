# QUENNE QUADRA-EDGE — Real-world dataset validation & cross-hardware protocol v1.0

2 January 2027 JST · GEN III parallel research track, QUENNE Research Institute.
Does not alter the Phase IX ISO or physical release gate.

## Data and methodology

The [scikit-learn digits dataset](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html)
contains 1,797 labeled 8×8 handwritten digit images (64 pixel values each, 0–16)
from the UCI optical handwritten digit dataset. The dataset is loaded from the installed
scikit-learn library, not republished in this repository. The software stratifies
an internal holdout using seed 20270102, with 1,438 training and 359 holdout images.
This is a split within sklearn's copy of the original UCI test set; writer IDs
are absent. It does not establish unseen-writer or external dataset generalization.

Fixed nearest-class-centroid classifier, Euclidean distance; training only on the
training partition, with deterministic feature extraction and no holdout tuning.
All feature modes use the same indices and classifier family:
- Raw: 64 normalized pixels, the classical reference.
- Binary: sixteen 2×2 block means computed with integer matrix multiplication.
- Photonic: eight ideal differential intensities on neighboring pooled blocks.
- Quantum: four quadrant means encoded in simulated two-qubit probability circuits;
  64 seeded samples/circuit. This is not physical quantum measurement.
- Neuromorphic: four quadrant means encoded as constant drives for a 40-step
  leaky integrate-and-fire network (zero recurrent weights in this application).
- QUADRA fusion: concatenated four feature blocks with equal block squared-distance
  weights. This is a fixed feature representation, not the earlier adaptive routing policy.

Every timing measures feature extraction and prediction over the same first 64
holdout samples (training omitted): 2 warmups, 9 timed batches, monotonic wall clock,
median and nearest-rank p95. For 9 samples p95 is the maximum, a noisy estimate.
Raw timings and predictions' SHA-256, confusion matrices, dataset/source and split
hashes are in [the measured receipt](realworld-benchmark-results.json).

## Recorded result

On Linux x86-64, Python 3.12.16, scikit-learn 1.8.0, raw accuracy was 320/359
(89.14%) and integrated feature fusion was 285/359 (79.39%). The fusion did not
outperform the raw baseline in accuracy or latency. This negative result is
retained as a useful constraint on the architecture. Binary pooling reduced
dimensionality but lost accuracy. No claim of quantum advantage, improved energy,
or production recognition capability is made.

## Run on another test device

Clone the GEN III development branch from GitHub. Use an isolated virtual environment
with Python 3.12 and scikit-learn 1.8.0 (installing dependencies may require internet):
```sh
git clone --branch gen-iii-development https://github.com/nickjaimes/QUENNE-NEXUS-OS-.git
cd QUENNE-NEXUS-OS-
python3 -m venv .venv-quadra
source .venv-quadra/bin/activate
python -m pip install scikit-learn==1.8.0
python -m unittest discover -s gen3 -p test_realworld_benchmark.py -v
python gen3/realworld_benchmark.py --output benchmark-this-host.json
python gen3/realworld_benchmark.py --compare gen3/realworld-benchmark-results.json benchmark-this-host.json
```
If the pinned sklearn build is not compatible with a device, do not assume a
different dataset version is identical; report the limitation and compare only when
dataset/source/split hashes and prediction evidence agree.
The comparer refuses changed dataset/source/protocol/results, validates raw timing
samples and summary statistics, and returns relative median time for each mode.
An operator-supplied receipt is not independently authenticated; no device
serials or hostnames are collected. Python/library versions may differ but must
be disclosed. Run on idle equipment, record power/thermal conditions separately,
and repeat sessions before claiming device performance differences.

## Cross-hardware status

Only the development executor has been measured. Second physical host, MacBook
Pro 2019, MacBook Air 2015, MacBook Pro 2012 and other operating systems:
not measured in this pilot. No hardware ranking. No ISO flash is required to
run the user-space benchmark. No production deployment or Phase X approval.

## Next gates

Evaluate data with writer-disjoint splits, compare against stronger classifiers and
simple downsampling alternatives, design features on training data only, and
measure repeatable cross-device performance on identical workloads. Do not select
a new design using the same holdout as if it were independent confirmation.

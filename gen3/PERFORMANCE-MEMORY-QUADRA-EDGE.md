# QUADRA-EDGE — Persistent Performance Memory & Governed Self-Optimization v1.0

Local research release, January 3, 2027. Phase IX physical validation remains on standby; Phase X is not started.

## Workflow
A SQLite store retains immutable version records and a hash-linked event history. Initial registration checks the profile's source, runtime, selected route quality, and numerical outputs. Recalibration proposes a new profile, not an automatic activation. Eight contexts each have three distinct synthetic validation batches and 11 paired alternating measurements. The numerical oracle is outside the timings. A changed route is eligible only if all numerical checks pass, no context's median ratio exceeds 1.10, and the geometric mean ratio over changed contexts is at most 0.95. Unchanged routes are measured once, so this is a comparative gate, not absolute degradation detection.

An explicit proposal digest is required for promotion, binds to the current activation, and cannot be reused after promotion or rollback. Monitoring compares the active and preceding activated profile. Rollback requires a separate preview and approval digest. A transactional event replay rejects invalid history and unbound records. Execution checks output quality each time.

## Local use
From the repository's gen3 directory, using Python 3 on the target CPU:
```sh
python3 multiworkload_intelligence.py --output my-report.json --output-profile my-profile.json
python3 performance_memory.py --db local.sqlite init --profile my-profile.json
python3 performance_memory.py --db local.sqlite recalibrate
python3 performance_memory.py --db local.sqlite status
# Only if eligible and explicitly approved; substitute values from the proposal:
python3 performance_memory.py --db local.sqlite promote --version VERSION --approve DIGEST
python3 performance_memory.py --db local.sqlite monitor
python3 performance_memory.py --db local.sqlite rollback-preview
python3 performance_memory.py --db local.sqlite rollback --approve DIGEST
python3 performance_memory.py --db local.sqlite run --task probability --input multiworkload-example.json
python3 -m unittest discover -p 'test_*.py'
python3 demo_performance_memory.py --db disposable.sqlite --output new-evidence.json
```

## Measured evidence
See performance-memory-evidence.json for all samples, route choices, and event hashes. The natural recalibration, separate deliberate route reversal, and supervised disposable lifecycle are distinguishable. Tests additionally inject gate results for deterministic stale-approval, rejection, monitoring and rollback coverage; those are not benchmark measurements. Neither the demo database nor approval authority is deployed to the web console.

## Limits
CPU only; synthetic inputs; no physical quantum/photonic/neuromorphic hardware, energy or cross-machine advantage claimed. Timing is not end-to-end and depends on workload and load. Local approval digests are not identity authentication. Hash chaining can detect accidental or partial modification but is not tamper-proof against an administrator rewriting the database. Version profiles bind to the existing engine source/runtime and must be recalibrated after changes. Monitoring and promotion are operator-supervised, not autonomous. Backup and access control of the local SQLite file remain operator responsibilities.

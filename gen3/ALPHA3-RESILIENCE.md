# GEN III HYPERCORE Alpha 3 — distributed resilience and recovery

Version 0.3.0-alpha.3. Experimental, local single-operator coordinator. Alpha 2's bounded CPU-only execution and mutual-TLS trust model are preserved.

## Durable checkpoint design

The CLI now opens a private SQLite journal in `~/.local/state/quenne-nexus/gen3` by default (override with --state-dir). One local owner at a time; owned 0700 directory, 0600 regular files, exclusive file lock, transactions and SQLite FULL synchronous mode. Use a trusted local filesystem; this is not tamper-proof, encrypted or a certified power-loss-safe store. No approvals, digests, task parameters, remote task identifiers, certificate fingerprints, secrets or output payloads are persisted. Operator-chosen job and node identifiers do appear, so avoid sensitive names. Logical retention keeps the latest 64 batches and any active checkpoints; not secure erasure.

A proposed batch writes its child checkpoints before displaying the proposal. Approval is recorded transactionally; the digest remains memory-only. Each child must commit a DISPATCH_INTENT record before its network call. A failed approval or intent write blocks new dispatch; a failure after an already committed intent is conservatively reported as uncertain. Already committed in-flight intents may continue. A child may be cancelled only prior to intent, never claimed cancelled at the remote node.

After a coordinator exits abruptly, reopening the journal changes PROPOSED/APPROVED children to INTERRUPTED_BEFORE_DISPATCH and DISPATCH_INTENT children to INTERRUPTED_OUTCOME_UNKNOWN. The latter may or may not have reached the remote worker. Completed, cancelled and deferred records remain unchanged. Recovery never loads prior parameters, reuses approvals, retries, or contacts nodes. The operator must investigate unknown outcomes before deciding on a new, explicitly approved action.

## Operation

Use the existing Alpha 2 private lab configuration and fixed CPU trial descriptors:

```sh
python3 gen3/batch.py --mesh-config /private/lab/mesh.json --jobs /private/lab/jobs.json
python3 gen3/batch.py --status
```

The status command opens the journal, performs startup interruption classification if necessary and reports redacted checkpoints without network access; it cannot open the same journal concurrently with a running coordinator. In-process Batch.status reports state, approval consumption and storage faults. The API supports a journal-free test/research mode, but the CLI always uses durable state.

Before approval, enter REPLAN instead of the digest to invalidate the unused proposal and recompute on fresh authenticated resource samples. Previously explicitly cancelled jobs are excluded; deferred jobs can be reconsidered. The replacement gets a new batch identifier, child task IDs and digest; prior approval cannot authorize it. No automatic relocation or recovery dispatch occurs. Replanning after approval is refused.

## Verification

26 GEN III tests passed locally on Linux, including separate-process abrupt exit recovery, durable two-node fixed CPU subprocess execution, failure before approval/dispatch, uncertainty after dispatch-storage failure, cancelled-job exclusion from replanning, and exclusive journal ownership. Alpha 2 GitHub Actions run 52273875631 passed; Alpha 3 CI requires fresh evidence.

Not validated: physical multi-host deployments, power-loss durability across real storage devices, live distributed inference, physical accelerator execution, remote termination, replicated consensus, production security certification or a standalone bootable operating system.

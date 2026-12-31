# QUENNE NEXUS OS — Unified Application Ecosystem Phase V
Intelligent Application Lifecycle & Adaptive Resource Management · 31 December 2026

Phases II–IV retain public discovery, pinned compatibility and dependency evidence, gated curated APT installs, empty versioned Python environments and container plans.

## Native read-only lifecycle monitor
```sh
python3 gen3/application_center/lifecycle.py sample --seconds 0.5 --workload ai
python3 gen3/application_center/lifecycle.py sample --seconds 1 --pid YOUR_PID
python3 gen3/application_center/lifecycle.py runtimes REPOSITORY
python3 gen3/application_center/lifecycle.py updates REPOSITORY
```
Replace PID and repository placeholders. Linux CPU utilization is the delta of aggregate /proc/stat ticks over the chosen sampling interval; memory uses MemAvailable; disk uses the filesystem containing the runtime root (or its nearest existing ancestor). These are Linux-visible measurements, not necessarily cgroup limits or the physical machine's full capacity; logical CPU count is descriptive. Optional PID sampling is restricted to same-user processes, checks start-time consistency and reports CPU as a percentage of one core (can exceed 100%) and resident set size. A disappearing or inaccessible process yields no process measurement. No process is started, stopped, signaled or modified. This is a snapshot tool, not a continuous daemon.

The runtime lifecycle report distinguishes prepared/selected/incomplete local records by metadata and venv configuration presence. It never executes an environment or asserts application running/healthy, and is not an integrity attestation. The update report compares the selected commit against the observed default-branch commit; difference may be newer, older or unrelated and requires review. No update installed or approved.

Advisory profiles use configurable-in-code thresholds: CPU and memory >=85%, storage >=90%; below 60% across the three metrics indicates headroom for benchmarking, not a capacity guarantee. QUADRA-EDGE recommendations are CPU/classical baseline or hardware evaluation/simulation guidance only. No accelerator discovery or resource-limit enforcement is claimed. No cgroup, scheduling, governor, storage cleanup, package update or runtime selection changes are made.

## Web dashboard
Open Lifecycle & Resources. Import JSON output locally in the browser or use labeled hypothetical percentages. Example exports in the intended Linux system:
```sh
quenne-lifecycle sample --seconds 1 > resource-sample.json
quenne-lifecycle runtimes REPOSITORY > runtime-records.json
quenne-lifecycle updates REPOSITORY > update-review.json
```
These commands create local report files when explicitly run. Import does not upload the file to a server or authenticate its provenance. Browser update review reads public GitHub metadata only, subject to API limits. No host telemetry is read from the browser, no command is executed and no resource policy is applied. The native Application Center includes a local measurement and record overview.

## Verification
```sh
python3 -m unittest discover -s gen3/application_center -v
node --test gen3/application_center/test-*.cjs
```
Tests include live Linux resource and same-user process samples in the development executor, mocked GitHub updates, real empty temporary Python venvs, record-state validation, and report import rules. Actual target-machine monitoring, cgroup enforcement, live browser API behavior, container/application execution and a new ISO boot remain unverified. A fresh live-image build stages the quenne-lifecycle wrapper. Official app numbering remains independently governed.

## Phase VI — Unified Application Registry & Native Execution Integration

The repository directory is not a numbered application register. Import the founder-approved register using this JSON schema (empty starter, never invented numbers):
```json
{"schema":"quenne-official-register-v1","records":[]}
```
Each supplied record has a unique positive integer number, title, optional kind (Unknown, Web, Linux, Python, Node.js, Container, Research, Other), and optional repositoryId (decimal string or null). Match by stable public GitHub ID, not names. A missing ID remains unmapped; an ID not in the public catalog remains unverified; name changes retain mapping by ID. Multiple official works can share a repository. A mapping does not prove release, executable compatibility, or source authenticity. Private repository data and credentials must remain outside the public catalog. The browser stores the imported register locally and supports manual mappings, search, export and clear; it never uploads the register or launches native code.

Native commands from the development checkout:
```sh
python3 gen3/application_center/registry.py official-register.json
python3 gen3/application_center/registry.py official-register.json --catalog synchronized-public-catalog.json
python3 gen3/application_center/native_launch.py plan REGISTRY/IMAGE@sha256:DIGEST
python3 gen3/application_center/native_launch.py run REGISTRY/IMAGE@sha256:DIGEST
```
Replace placeholders using a reviewed image already present in the local Podman image store. The live-image preparation stages quenne-registry and quenne-launch wrappers. Podman is not bundled or installed by Phase VI; install a trusted distribution package independently if desired. Native execution accepts a fully qualified digest-pinned image only, checks the process is non-root and Podman rootless/cgroup v2 with delegated CPU, memory and PID controllers, requires an interactive RUN confirmation, disables pulls, network, proxy forwarding, image-declared volumes, host PID/IPC sharing and privilege escalation. The container has a read-only root filesystem, 128 PID, 512 MiB memory, one CPU and 60 second runtime limits. No arbitrary arguments, mounts, repository builds or package installs are accepted. These are defense-in-depth constraints, not an assurance that running untrusted images is safe. No image is automatically produced or bound to an official application from registry content. The browser generates instructions only.

Verification: 62 Python and 40 JavaScript automated tests, including registry schema, duplicate rejection, stable identity, unmapped records, guarded launch command construction, mocked rootless checks and approval refusal. Browser QA verified 16 checks, including import confirmation, exact mapping, local persistence, unsafe launch rejection, dark theme and four viewport widths. No reviewed project container was available to execute, no target-machine Podman compatibility or ISO boot is certified, and no official numbered register was supplied for reconciliation. The native runtime remains a candidate.

### Phase VI continuation — Provisional candidate registry

Continue independent engineering when the governing numbered register is unavailable. The candidate registry lists each public GitHub repository by stable ID, not an invented official application number. The last bundled snapshot has 431 public repositories (424 source available, 7 empty); synchronization may change that count. In the browser Application Registry, filter and manually triage candidates as Application candidate, Research/support, Needs review, or Excluded. Unreviewed is the default. The browser keeps manual decisions locally, exports a report and decision JSON, and links to the existing pinned source assessment. The official imported register is separate; later reconciliation associates existing review decisions with supplied official numbers by repository ID, without changing the numbers or implying native readiness.

Native report commands:
```sh
python3 gen3/application_center/candidate_registry.py
python3 gen3/application_center/candidate_registry.py --official official-register.json --reviews quenne-candidate-reviews.json
```
The staged live-image launcher is quenne-candidates. A report may be saved locally; no native code or GitHub project executes. Review decisions and numbered application records are not authenticated by the importer. No claim is made that all 431 repositories are independent applications. Actual rootless execution and a new ISO build remain unverified.

Validation: 66 Python tests, 44 JavaScript tests, 15 candidate-registry browser checks (including 320/390/430/768px, dark theme, persisted triage, synthetic official mapping and mocked pinned assessment). Real source compatibility remains per-project; no live test result is fabricated.

## Phase VII — Intelligent Application Testing & Native Execution Verification

Phase VII adds a separate Application Verification Center. Inspect one public repository at a time: its stable numeric GitHub ID must match the selected catalog row, source is pinned to a commit, and root manifest markers generate review-oriented test profiles. These profiles do not install dependencies or run project code. A manually entered commit remains operator-supplied evidence. Private repository discovery and official numbers are not fabricated.

### Native verification commands
From a development checkout:
```sh
python3 gen3/application_center/verification.py probe --output local-probe.json
python3 gen3/application_center/verification.py plan --repo-id REPOSITORY_ID --commit FULL_COMMIT_SHA --image REGISTRY/IMAGE@sha256:DIGEST
python3 gen3/application_center/verification.py container --repo-id REPOSITORY_ID --commit FULL_COMMIT_SHA --image REGISTRY/IMAGE@sha256:DIGEST --output quenne-native-report.json
```
Replace placeholders with reviewed local inputs. The staged live-image wrapper is quenne-verify. Output paths must be new files. The built-in fixture uses the local Python interpreter with isolated flags, an empty environment, temporary working directory and ten-second timeout; it checks a known hash and deterministic sum. A real development Linux probe report is stored under evidence/development-probe.json. This is not an application or user-device test. The container action additionally requires an interactive typed VERIFY and delegates to the Phase VI rootless launcher, refusing root, missing delegated controllers or unsafe image names. No pull, source build, new packages, arbitrary commands, or remote execution are attempted. The container uses a local digest-pinned image only; the association with a source commit is operator-asserted and not proven by the verifier.

Outcomes distinguish expected fixed-probe output, zero/nonzero container exit, reserved Podman/command error codes (125–127), and blocked/error without an exit code. Zero exit alone does not prove the application completed a functional test or is safe. No report grants installation or certification. No automated project test code is executed by the hosted browser. The browser validates JSON format, limits collections to 250 records, rejects conflicting report IDs, deduplicates identical reports, stores locally, supports export and explicit clear, and flags a report whose source commit differs from the currently inspected source pin. Imported evidence is unauthenticated; a successful-looking JSON file is not trusted execution proof.

Validation: 76 Python and 51 JavaScript tests, plus 20 browser checks at 320/390/430/768px covering dark theme, mocked pinned-source profile, manual plan generation, approval, inconsistent/conflicting evidence rejection, persistence and filters. The fixed Python fixture executes in real development Linux. Container calls in tests are mocked; no Podman installation or reviewed app image was present in the development environment. Actual application execution, target-machine compatibility, and new ISO boot remain unverified.

## Phase VIII — Intelligent Application Packaging & Verified Distribution

The Package Distribution workspace generates manual packaging plans for reviewed, already-built artifacts and verifies selected local archives against release descriptors; it does not install or execute uploaded applications. The native builder creates deterministic ZIP_STORED bundles with a canonical manifest containing artifact SHA-256 hashes, sizes, identity, version and operator-supplied source pin. Input artifacts must be regular non-symlink files with safe unique basenames (1–32 files, 16 MiB each, 32 MiB total). Output paths must be new. Native verification checks the detached descriptor, archive size and digest, canonical manifest, all artifact hashes, safe member names and types, and rejects inconsistent or duplicate entries without extracting the archive.

Example from the repository root, with reviewed inputs and real IDs substituted:
```sh
python3 gen3/application_center/distribution.py build --name app --version 1.0.0 --repo-id REPO_ID --commit FULL_COMMIT --output app-1.0.0.zip -- app.deb
python3 gen3/application_center/distribution.py verify app-1.0.0.zip app-1.0.0.release.json
python3 gen3/application_center/distribution.py fingerprint publisher.pem
python3 gen3/application_center/distribution.py sign app-1.0.0.zip app-1.0.0.release.json --private-key publisher-private.pem --output app.sig
python3 gen3/application_center/distribution.py verify app-1.0.0.zip app-1.0.0.release.json --signature app.sig --public-key publisher.pem --key-sha256 TRUSTED_SHA256
python3 gen3/application_center/build_demo_package.py NEW_OUTPUT_DIR
```

The staged live-image wrapper is quenne-package. For browser verification export the publisher's public key as SPKI DER with `openssl pkey -pubin -in publisher.pem -outform DER -out publisher.der`. Obtain the expected SHA-256 public-key fingerprint independently of the archive and signature. Ed25519 verification authenticates the descriptor against that pinned key, not the safety of the artifact or the operator's claimed source identity. Browser verification checks archive bytes and optional signature only; use the native verifier for inner member checks. No production signing key is provisioned or published. Only temporary test keys were used.

The downloadable unsigned development fixture contains an actual Debian package with a fixed, harmless Python probe. Its extracted probe was executed without installing the package. The bundle was rebuilt byte-for-byte identically with the available development toolchain. Its descriptor and build evidence are under evidence/. It is not a general-purpose application release or production trust certificate.

Validation: 91 Python tests, 57 JavaScript tests, and 12 Chromium browser checks (320/390/430/768px no horizontal overflow, dark theme, plan validation, real archive integrity, tamper rejection and real ephemeral Ed25519 verification). This does not verify physical iOS Safari, actual installation, target-machine compatibility, new ISO boot, or packaging of the complete GitHub candidate catalog. Official application numbering remains subject to the institute register.

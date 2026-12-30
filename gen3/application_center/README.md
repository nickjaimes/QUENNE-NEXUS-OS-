# QUENNE NEXUS OS — Unified Application Ecosystem Phase IV
Intelligent Dependency Management & Isolated Application Runtime · 31 December 2026

## Discovery and dependency evidence
Phase II public discovery and Phase III pinned compatibility evidence and curated APT install gates remain available. Phase IV retrieves recognized regular root manifests (`requirements.txt`, `package.json`) at the assessed immutable commit, bounds response size, decodes UTF-8 and parses a conservative subset. Simple Python requirements and Node runtime/dev/optional/peer dependency declarations are shown. Direct URLs, local references, requirement includes, markers, extras, unsupported expressions and nonstandard declarations are counted for manual review; their raw values are not exported. Differing literal exact pins for the same normalized name are flagged for review, not definitively resolved conflicts; ranges, PEP 440 equivalence, transitive graph, lockfiles, pyproject.toml and other ecosystems are not resolved. No scripts are executed; no package manager is invoked. Private repos remain excluded.

## Native runtime
In Linux with Python 3 venv available:
```sh
python3 gen3/application_center/dependencies.py REPOSITORY
python3 gen3/application_center/runtime.py prepare REPOSITORY COMMIT_SHA
python3 gen3/application_center/runtime.py list REPOSITORY
python3 gen3/application_center/runtime.py select REPOSITORY COMMIT_SHA
```
Prepare creates a new empty Python venv, without pip, system-site packages, repository checkout or dependencies, under the user's XDG data directory (`quenne-nexus/runtimes`). The supplied commit is a version label, not a verified checkout; use an assessed commit from the app center. Existing versions are never overwritten. The selection record can be switched to a prior complete environment without deleting other versions. This does not automatically launch applications, change the active shell interpreter, restore application data, implement package rollback, or authenticate later environment modifications. A Python venv provides package separation, not a security sandbox.

```sh
python3 gen3/application_center/runtime.py container-plan registry.example/project/image@sha256:YOUR_64_HEX_DIGEST
```
Replace the example digest with a reviewed digest. The command emits a plan only, for locally present, digest-pinned OCI images with rootless Podman, no network, no host mounts, read-only container filesystem, dropped capabilities and resource limits. It never pulls, builds or runs an image. Actual host support, image identity and security review remain necessary.

The live-image source stages `quenne-dependencies` and `quenne-runtime` wrappers. A new ISO and boot validation are still needed. Web Application Center offers dependency report export, runtime plan export and restricted container plan export; no browser process runs Linux commands. GitHub synchronization and the official institutional application count remain separate.

## Local verification
```sh
python3 -m unittest discover -s gen3/application_center -v
node --test gen3/application_center/test-catalog-sync.cjs gen3/application_center/test-compatibility.cjs gen3/application_center/test-dependencies.cjs
```
Tests use mocked public API responses and mocked APT installs, and create real empty temporary virtual environments, verifying pip is absent, duplicate refusal and version selection. Actual dependency installation, application execution, container execution, live API behavior and fresh ISO boot are unverified.

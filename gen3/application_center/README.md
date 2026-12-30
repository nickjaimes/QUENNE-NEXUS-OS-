# QUENNE NEXUS OS — Unified Application Ecosystem Phase III
Intelligent Application Compatibility & Secure Installation · 31 December 2026

Phase II's dynamic public GitHub discovery and cache continue to work. The new evidence-based classifier fetches public repository metadata, the default branch commit and its root Git tree, verifies the pinned tree SHA, and reports recognized runtime/packaging and license file markers. It never clones, executes or installs code. Nine marker groups cover Python, Node.js, Rust, Go, JVM, containers, static web, Debian packaging and native build systems. A marker indicates possible tooling, not validated dependencies, license terms, vulnerability status or Linux support; nested projects require further review. Private, malformed, truncated or mismatched responses fail closed. GitHub API requests may be rate-limited; no credentials are requested.

## Linux development checkout
```sh
python3 gen3/application_center/center.py
python3 gen3/application_center/compatibility.py QUENNE-NEXUS-OS-
python3 gen3/application_center/secure_install.py plan git
```
The native live-image build recipe stages the launcher and two command wrappers: `quenne-assess REPOSITORY` and `quenne-secure-install plan APP_ID` (or `install APP_ID`). A fresh ISO build is required. For an explicitly approved *curated* package, run `quenne-secure-install install git` only from the intended Debian-compatible Linux test environment. This runs APT's simulation first, refusing failures, then requests the exact interactive approval phrase and leaves normal APT confirmation enabled. No shell is invoked, no GitHub source runs, and unauthenticated/insecure repository options, package removals, downgrades and held-package changes are not enabled. The configured host APT keys, repositories and package manager remain part of the trust boundary; review them before installing. No general GitHub installer, remote install, rollback guarantee or compatibility certification is provided. The existing Software Center retains its separate commands.

The web Application Center has an Assess button and downloadable evidence and plan JSON. The web planner cannot execute system commands. Browser cache and native cache remain local.

## Tests
```sh
python3 -m unittest discover -s gen3/application_center -v
node --test gen3/application_center/test-catalog-sync.cjs gen3/application_center/test-compatibility.cjs
```
Native install execution is mocked in tests. Live API behavior, actual APT transactions, Linux GUI behavior and a new ISO boot remain unverified. Official application numbers remain independently governed.

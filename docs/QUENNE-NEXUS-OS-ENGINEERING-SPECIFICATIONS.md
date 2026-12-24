# QUENNE NEXUS OS
## Engineering and Technical Specifications
### System Requirements, Architecture Interfaces, Verification & Implementation Baseline

| Document control | Value |
| --- | --- |
| Document ID | QRI-NEXUS-ENG-001 |
| Revision | 1.0 |
| Publication date | 24 December 2026 (JST) |
| Engineering baseline | GEN I — Foundation, v0.1.0 |
| Research program | Adaptive Hybrid Intelligence (AHI) |
| Institution | QUENNE Research Institute, Japan |
| Project founder | Nicolas E. Santiago |
| Repository | [QUENNE-NEXUS-OS-](https://github.com/nickjaimes/QUENNE-NEXUS-OS-) |
| Related research document | [QRI-NEXUS-WP-001 — Technical Whitepaper](QUENNE-NEXUS-OS-TECHNICAL-WHITEPAPER.md) |
| Status | Initial engineering baseline / proposed future requirements; not production certification |

> **Engineering intent:** Build a modular, governed intelligence layer over Linux, with a reproducible implementation, bounded interfaces, verifiable requirements and measurable research outcomes.

GEN I is an unprivileged user-space research prototype. It is **not** a bootable Linux image, autonomous system administrator, production cybersecurity product, physically connected quantum or photonic processor, or safety-certified robotics controller. This specification records what exists and defines testable targets for future implementations. It does not change the source code, certify compliance, or represent future requirements as achieved.

---

## 1. Document conventions and configuration baseline

### 1.1 Requirement language

- **SHALL** identifies a mandatory requirement for the indicated generation, not a blanket assertion that the current release satisfies it.
- **SHOULD** identifies a preferred engineering approach that requires documented justification if changed.
- **MAY** identifies an optional capability.
- **T** — directly exercised by a recorded GEN I smoke test or verification.
- **I** — implemented in the baseline code, not comprehensively validated.
- **S** — implemented as a simulation, calculation or workspace-only demonstration; not physical execution.
- **P** — proposed backlog requirement; implementation and verification pending.

Verification methods: **A** = analysis; **Isp** = code/document inspection; **D** = observed demonstration; **Tst** = automated or manual test. A method identifies how to verify the requirement; only a T status establishes recorded verification within the stated scope. Unimplemented future requirements have proposed acceptance criteria, not observed results.

Names such as GEN II and GEN III designate milestones, not guaranteed release dates. Numerical targets identified as proposed are illustrative starting settings to be confirmed by engineering tests, not contractual service levels.

### 1.2 Source configuration identification

| Item | Repository path | Baseline Git blob SHA |
| --- | --- | --- |
| Local runtime | [server.py](../server.py) | 3db356083b761405f60efc6bbca1f72c7413a159 |
| Frontend engine | [web/app.js](../web/app.js) | 9ccd21cc8c321fe6027f3e6e5554640d7ab474e9 |
| Test suite | [tests/test_runtime.py](../tests/test_runtime.py) | de330b887acbf90a68dd18af9368c94557fd250b |
| Engineering notes | [ARCHITECTURE.md](ARCHITECTURE.md) | 7370d0d197878889cc98b368100e1edcab541510 |
| Research whitepaper | [QUENNE-NEXUS-OS-TECHNICAL-WHITEPAPER.md](QUENNE-NEXUS-OS-TECHNICAL-WHITEPAPER.md) | 8953702ee6c8557b3c20bb02493cf33110e7bb94 |
| Roadmap | [ROADMAP.md](ROADMAP.md) | c731204f4644b253121dbe14f7afc24bf0feebb4 |

Baseline inspection shall be repeated after implementation changes. Blob hashes identify file contents rather than whole-system release commits. The final GEN I upload commit was 0cf94ea3c203fd0794f08f6a666b9355b0e66795; documentation commits followed.

## 2. System scope and operational concept

### 2.1 System objectives

| Objective | Engineering outcome |
| --- | --- |
| Accessibility | An understandable console for inspecting resources and running controlled research experiments |
| Intelligence | Optional, bounded model assistance with a local-first execution preference |
| Adaptability | Define, evaluate and eventually execute workload policies against compatible resources |
| Governance | Separate intent generation from authorization, execution and audit |
| Reliability | Explicit degraded modes, scoped recovery, reproducible state transitions |
| Extensibility | Typed adapters for processors, future remote nodes, scientific computing and sensors |
| Evidence | Distinguish operating telemetry, model output, simulated metrics and measured experimental results |

### 2.2 Operational modes

| Mode | Host access | Inference | Workspace data | Hardware execution |
| --- | --- | --- | --- | --- |
| Hosted browser lab | Browser-visible metadata only | No local-runtime proxy | Browser-local by origin | Calculations/simulations only |
| Local GEN I | Selected read-only Linux telemetry through loopback | Ollama service, if configured and reachable | Browser-local by origin | No scheduling, sensor or accelerator control |
| GEN II lab (P) | Authorized telemetry adapters and scoped user-level actions | Registered and classified model backends | Versioned state and policy audit | Controlled experiments on supported resources |
| GEN III lab (P) | Authenticated local/remote nodes | Policy-selected backends | Isolated distributed job state | Supported, explicitly authorized hardware |
| GEN IV lab (P) | Device-specific external adapters | Workload-specific | Provenance-tagged results | Verified simulator or physical device, explicitly identified |

### 2.3 System context

```mermaid
flowchart LR
    H["Human operator"] --> W["NEXUS browser console"]
    W <--> S["Origin-scoped browser storage"]
    W -->|"Local mode only"| L["Python runtime 127.0.0.1:8765"]
    L --> T["Read-only system information"]
    L -->|"Fixed loopback endpoint"| O["Ollama 127.0.0.1:11434"]
    O --> M["Configured model backend"]
    W -.->|"Hosted mode: no host API"| B["Browser metadata & simulation"]
```

Ollama may have additional configured backend behavior. A loopback connection does not prove that inference is always offline. No model is automatically installed by NEXUS.

### 2.4 Future logical component allocation

| Layer | Proposed responsibility | Deployment boundary |
| --- | --- | --- |
| Experience plane | Desktop-style interface, command requests, accessible feedback | Unprivileged user interface |
| Intelligence plane | Model registry, inference, typed intent proposals | Restricted user service |
| Policy plane | Identity, operation schema, entitlement, risk and approval | Independent authorization service |
| Execution plane | Approved task operations, deadlines, cancellation and result | Narrow capability-scoped adapters |
| Evidence plane | Telemetry, decisions, results and provenance | Separate observability and audit storage |
| Execution substrate | Linux processes, resource controllers and drivers | Existing Linux security boundary |
| Hardware/edge plane | Classical accelerators, nodes and scientific backends | Device/provider-specific trust boundary |

```mermaid
flowchart TB
    UI["Operator interface"] --> M["Model/intent proposer"]
    M -->|"Typed untrusted proposal"| V["Independent schema & policy validator"]
    UI -->|"Bound approval"| V
    V -->|"ALLOW with capability"| E["Restricted execution adapter"]
    V -->|"DENY / REVIEW"| UI
    E --> K["Linux / approved resource"]
    E --> A["Evidence & audit"]
    K --> T["Telemetry"]
    T --> M
```

No separate model policy daemon, privileged execution broker, or real distributed adapter exists in GEN I.

## 3. Platform and engineering configuration

### 3.1 Current bill of software

| Component | Baseline | Required? | Notes |
| --- | --- | --- | --- |
| Operating system | Linux research environment | Local mode | Other OS behavior not formally qualified |
| Python | 3.9 or later per project README | Local mode | Standard library; validate runtime on nominated versions |
| HTTP server | Python ThreadingHTTPServer / SimpleHTTPRequestHandler | Local mode | Research only; Python documents its unsuitability for production [R1] |
| Frontend | HTML, CSS, vanilla JavaScript | Both modes | Modern JavaScript and browser storage support |
| Cryptographic library | Browser Web Crypto | Vault | Secure-context availability required |
| Model service | Ollama | Optional | Separately installed, configured, and tested [R2, R3] |
| Node.js | Version not pinned | Optional | JavaScript syntax check, not a runtime dependency |
| Git | Compatible client | Source retrieval | Repository remains the source of truth |

### 3.2 Candidate laboratory hardware profiles

These are **proposed research profiles**, not manufacturer requirements, validated minimums or guaranteed performance.

| Profile | Candidate resources | Purpose | Qualification gate |
| --- | --- | --- | --- |
| LAB-A | x86-64 or ARM64 Linux VM, 2 vCPU, 4 GiB RAM, 10 GiB available disk | Console, runtime and basic tests without LLM | Smoke suite, resource measurement and browser tests |
| LAB-B | 4+ logical CPUs, 16 GiB RAM, model-dependent disk | Small compatible CPU/local model research | Verify model fit, latency and output; adjust memory as measured |
| LAB-C | 8+ logical CPUs, 32 GiB RAM, supported discrete accelerator where available | Hardware-assisted inference and adaptive workload research | Driver and runtime qualification, device-specific memory and thermal budgets |
| LAB-D | Two isolated Linux lab hosts, separately authenticated | Distributed research | Node identity, network failure tests and job isolation |
| LAB-E | Vendor SDK and verified simulator or physical quantum/photonic/neuromorphic research device | GEN IV experiments | Backend-specific compatibility and independent measurement |

Actual model memory may exceed a candidate profile depending on parameters, quantization and context length. Do not use these examples to promise minimum throughput, device compatibility, or real-time operation.

### 3.3 Candidate platform qualification matrix

| Target | Current qualification |
| --- | --- |
| Development Linux environment | Five smoke tests previously passed |
| Ubuntu LTS / Fedora | Planned targeted testing; no particular release certified |
| macOS Linux VM | Proposed development setup; not validated |
| ARM64 Linux | Planned portability testing |
| Windows / macOS native host | Not a qualified GEN I target |
| GPU/NPU/FPGA/QPU physical hardware | Not qualified or connected by NEXUS |

## 4. System requirements baseline

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| SYS-001 | SHALL render the console with twelve named subsystem modules. | I | T | D, VT-001 |
| SYS-002 | SHALL restrict hosted mode to browser metadata and local research tools; no remote host control. | I | I | Isp, VT-006 |
| SYS-003 | SHALL provide a local research runtime without requiring administrator privileges. | I | T | Tst, VT-002 |
| SYS-004 | SHALL visibly distinguish hosted/browser and local-runtime modes. | I | I | D, VT-006 |
| SYS-005 | SHALL identify every simulated result as simulation, calculation or sample data; SHALL NOT report it as real hardware execution. | I | S | Isp, VT-014–018 |
| SYS-006 | SHALL degrade without requiring Ollama for other modules. | I | I | Tst, VT-007 |
| SYS-007 | SHALL keep operating-system privileges separate from language-model output. | I | I | Isp, VT-009 |
| SYS-008 | SHALL provide explicit feedback for unavailable integrations and rejected operations. | I | I | Tst, VT-007–010 |
| SYS-009 | SHALL establish an authenticated, independently enforced operation policy before executing host-changing requests. | II | P | Tst, FT-001 |
| SYS-010 | SHALL identify software version, execution mode and backend provenance in exported experimental results. | II | P | Tst, FT-002 |
| SYS-011 | SHALL deliver an independently reproducible, testable Linux image before claiming to be an installable distribution. | III | P | D, FT-008 |
| SYS-012 | SHALL retain an approved conventional fallback wherever feasible, and deny unsafe fallback. | II | P | Tst, FT-003 |

## 5. Detailed subsystem engineering requirements

### 5.1 NEXUS CORE — System information and capability inventory

Inputs: platform APIs or browser metadata. Outputs: named telemetry fields, optional values, readable report. No direct control operations.

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| COR-001 | SHALL report runtime identity, platform, architecture and logical processor count. | I | I | Tst, VT-003, VT-011 (identity and selected fields tested) |
| COR-002 | SHALL report total physical memory in GiB, load averages and uptime when available; unavailable host values SHALL be represented as null. | I | I | Tst, VT-011 |
| COR-003 | SHALL use browser-visible information only when not connected to the local runtime; SHALL label memory estimates rather than presenting them as precise host readings. | I | I | D, VT-006 |
| COR-004 | SHALL expose a versioned capability inventory with timestamp, freshness and measurement units for supported devices. | II | P | Tst, FT-002 |
| COR-005 | SHALL avoid continuous hardware polling until sample periods and resource budgets are explicitly configured. | II | P | A, FT-002 |

Load averages are conventional platform load indicators, not CPU percentages. CPU count is logical capacity, not available isolated cores. GEN I does not enumerate accelerator drivers or report temperature, utilization percentages or per-process memory.

### 5.2 NEXUS MIND — Inference interface and routing

Inputs: selected model identifier and user prompt. Outputs: text response or error. Current backend: local Ollama API only.

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| MND-001 | SHALL query the configured loopback Ollama service for model names. | I | I | Tst, VT-007 |
| MND-002 | SHALL accept only a listed model and a nonempty bounded prompt. | I | I | Tst, VT-005, VT-008 |
| MND-003 | SHALL request nonstreaming chat with a bounded output request and timeout. | I | I | Isp, VT-008 |
| MND-004 | SHALL display an explicit unavailable state when no model backend can be reached; SHALL NOT fabricate an AI response. | I | I | D, VT-007 |
| MND-005 | SHALL classify and enforce local versus remote execution, supported model capabilities and permitted data classes. | II | P | Tst, FT-004 |
| MND-006 | SHALL keep prompts, model output and proposed operations untrusted until separately validated. | II | P | Tst, FT-001 |
| MND-007 | SHALL implement configurable inference concurrency, deadlines, cancellation and per-user resource quotas. | II | P | Tst, FT-004 |

The current adapter does **not** establish that a listed model is local-only, nor enforce egress isolation. A model may be installed and still use a remote service depending on its configuration. There is no tool-calling loop, agent execution, automatic download or multi-provider router in GEN I.

### 5.3 NEXUS ADAPT — Placement and scheduling research

Inputs: selected workload category, descriptive optimization priority. Outputs: deterministic placement suggestion.

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| ADP-001 | SHALL return rule-based candidate device categories for the five supported workload options. | I | S | Tst, VT-014 |
| ADP-002 | SHALL identify placement as simulated and keep host scheduling unchanged. | I | S | D, VT-014 |
| ADP-003 | SHALL filter candidate resources against hard trust, capability, memory, locality and freshness constraints before ranking. | II | P | Tst, FT-003 |
| ADP-004 | SHALL record the selected policy, input measurements, chosen resource and decision reason. | II | P | Tst, FT-002, FT-003 |
| ADP-005 | SHALL benchmark delegated user-space resource controls before any privileged scheduler experiment. | II | P | Tst, FT-005 |

### 5.4 NEXUS SHIELD — Governance and audit

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| SHD-001 | SHALL request explicit confirmation for selected workspace restore, removal and profile operations. | I | I | D, VT-010 |
| SHD-002 | SHALL retain up to 100 recent local activity entries and allow JSON export. | I | I | Tst, VT-012 |
| SHD-003 | SHALL NOT claim that the local activity log is immutable, audited access control, antivirus or firewall protection. | I | I | Isp |
| SHD-004 | SHALL deny operations not in a versioned capability allowlist. | II | P | Tst, FT-001 |
| SHD-005 | SHALL bind authorization to actor, operation, exact parameters, expiry and expected result scope; changed parameters SHALL require reevaluation. | II | P | Tst, FT-001 |
| SHD-006 | SHALL maintain a durable audit record with integrity protection and secret redaction. | II | P | Tst, FT-006 |

### 5.5 NEXUS HEAL — Scoped workspace recovery

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| HEL-001 | SHALL run workspace-level diagnostics and state explicitly that host files were not scanned. | I | I | D, VT-013 |
| HEL-002 | SHALL save named snapshots containing profile, virtual nodes and virtual sensor rules. | I | I | Tst, VT-013 |
| HEL-003 | SHALL restore only those settings after confirmation, leaving vault entries and other excluded state unchanged. | I | I | Tst, VT-013 |
| HEL-004 | SHALL validate snapshot schema and compatibility before future automated restoration. | II | P | Tst, FT-006 |
| HEL-005 | SHALL prove bounded application/deployment recovery in a disposable VM before claiming OS-level repair or rollback. | II | P | Tst, FT-007 |

### 5.6 NEXUS MESH — Resource federation

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| MSH-001 | SHALL permit a virtual node label and integer slot count between 1 and 1,000. | I | S | Tst, VT-015 |
| MSH-002 | SHALL allocate 1–100,000 simulated unit jobs, in node inventory order, without exceeding each node's virtual slot capacity. | I | S | Tst, VT-015 |
| MSH-003 | SHALL report unassigned jobs; SHALL NOT contact or discover remote hardware. | I | S | Tst, VT-015 |
| MSH-004 | SHALL register authenticated node identities, explicit trust state, capability descriptors and bounded lifetimes. | III | P | Tst, FT-009 |
| MSH-005 | SHALL reconcile job leases, idempotency identifiers and failure state before retries. | III | P | Tst, FT-009 |
| MSH-006 | SHALL enforce data locality, approved endpoints, workload isolation and per-node quotas. | III | P | Tst, FT-009 |

### 5.7 NEXUS MEMORY — Knowledge vault

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| MEM-001 | SHALL derive a 256-bit AES-GCM key from a supplied passphrase using PBKDF2-HMAC-SHA256, random 16-byte salt and 250,000 iterations. | I | I | Isp, VT-016 |
| MEM-002 | SHALL encrypt each note using a fresh random 12-byte IV and persist ciphertext rather than plaintext note content. | I | I | Tst, VT-016 |
| MEM-003 | SHALL reject authentication failure or corrupted records on unlock rather than displaying invalid plaintext. | I | I | Tst, VT-016 |
| MEM-004 | SHALL remove the application's unlocked-key/notes reference when the user locks the vault; SHALL NOT claim guaranteed memory erasure. | I | I | Tst, VT-016 |
| MEM-005 | SHALL keep passphrases out of persisted workspace state; SHALL disclose that storage loss or forgotten passphrases are unrecoverable in GEN I. | I | I | Isp, VT-016 |
| MEM-006 | SHALL evaluate KDF parameters, access timeouts, backup integrity, schema migration, authentication of metadata and recovery strategy before production use. | II | P | Tst, FT-006 |

The current minimum input length is eight characters. That threshold is not a claim of password strength. Browser scripts or an attacker with local account access can compromise an unlocked vault. GEN I does not provide syncing, secure deletion, browser storage capacity management or guaranteed memory zeroization [R4].

### 5.8 NEXUS QUANTUM — Classical statistical circuit lab

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| QNT-001 | SHALL expose four predefined probability distributions using an explicit basis convention. | I | S | Tst, VT-017 |
| QNT-002 | SHALL accept 1–100,000 shots and display measured sample counts and expected probabilities. | I | S | Tst, VT-017 |
| QNT-003 | SHALL label results as classical random sampling, not physical QPU execution. | I | S | D, VT-017 |
| QNT-004 | SHALL implement validated circuit semantics, configurable reproducible seeds, noise models where supported and reference-vector tests before describing itself as a general simulator. | IV | P | Tst, FT-010 |
| QNT-005 | SHALL record execution mode, backend identity, qubit map, circuit digest, shot count and result provenance for each hardware-backed job. | IV | P | Tst, FT-010 |

### 5.9 NEXUS PHOTON — Optical calculation module

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| PHT-001 | SHALL compute loss and receiver power using the user-entered distance, attenuation, other losses and transmitter power. | I | S | Tst, VT-018 |
| PHT-002 | SHALL display correct units (dB and dBm) and identify results as calculation, not measured hardware performance. | I | S | D, VT-018 |
| PHT-003 | SHALL validate external device interfaces against supported wavelengths, protocols and device specifications before any hardware integration. | IV | P | Tst, FT-011 |
| PHT-004 | SHALL separate optical propagation/link-budget evidence, photonic compute benchmarks and general simulation results. | IV | P | A, FT-011 |

### 5.10 NEXUS ECO — Energy and thermal research

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| ECO-001 | SHALL calculate daily and 30-day energy and estimated cost from supplied power, time and price. | I | S | Tst, VT-019 |
| ECO-002 | SHALL persist Balanced, Performance or Efficiency as a workspace preference only, after confirmation. | I | I | D, VT-010 |
| ECO-003 | SHALL NOT change the host's clock speed, power governor or thermal protection in GEN I. | I | I | Isp |
| ECO-004 | SHALL collect timestamped device-specific energy/temperature measurements with calibration and validity indicators where supported. | II | P | Tst, FT-005 |
| ECO-005 | SHALL compare energy per successfully completed workload against a controlled baseline, including run-time overhead. | II | P | A, FT-005 |

### 5.11 NEXUS SENSE — Virtual sensor event processing

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| SNS-001 | SHALL support named virtual thresholds over the documented finite numeric input range. | I | S | Tst, VT-020 |
| SNS-002 | SHALL produce ALERT when the supplied reading is greater than or equal to threshold, and NORMAL otherwise. | I | S | Tst, VT-020 |
| SNS-003 | SHALL NOT command physical devices or infer real sensor status from virtual readings. | I | S | Isp, VT-020 |
| SNS-004 | SHALL validate real sensor identity, units, timestamp, quality and freshness before incorporating measurements. | III | P | Tst, FT-012 |
| SNS-005 | SHALL exclude safety-critical actuation from general AI control; physical operation requires independent domain safety systems and qualification. | III | P | A, FT-012 |

### 5.12 NEXUS COMMAND — Restricted command interface

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| CMD-001 | SHALL accept only supported commands and reject unknown text without shell execution. | I | I | Tst, VT-009 |
| CMD-002 | SHALL allow navigation to a known module, status and help operations. | I | I | D, VT-009 |
| CMD-003 | SHALL request confirmation for an accepted profile-change command. | I | I | D, VT-010 |
| CMD-004 | SHALL use a typed intent envelope instead of passing arbitrary model-generated commands to an execution process. | II | P | Tst, FT-001 |
| CMD-005 | SHALL preserve a direct non-AI control path for all safety-relevant operations. | II | P | D, FT-001 |

## 6. GEN I interface control specification (ICD)

### 6.1 Protocol constants

| Parameter | GEN I value |
| --- | --- |
| Bind address | 127.0.0.1 (IPv4 loopback) |
| Port | TCP 8765 |
| Accepted Host values | 127.0.0.1:8765, localhost:8765 |
| Accepted nonempty Origin values | http://127.0.0.1:8765, http://localhost:8765 |
| GET Origin rule | None or allowlisted origin |
| POST Origin rule | Explicit allowlisted origin required |
| Upstream URL | http://127.0.0.1:11434 |
| Chat content type | application/json |
| Maximum declared request body | 65,536 bytes |
| Prompt string length | 1–16,000 characters (Python len) |
| Upstream response read ceiling | 8,000,000 bytes |
| Model-list timeout | 5 seconds upstream operation timeout |
| Chat timeout | 180 seconds upstream operation timeout; list lookup is separate |
| Requested generation limit | 1,024 tokens (Ollama option num_predict) |
| Chat streaming | false |
| API authentication | No dedicated identity/session authentication in GEN I |

The origin check uses a set of two accepted origins, rather than a rigorous match between the individual Host and Origin. An origin header can be supplied by a non-browser client; this check is not authentication. The upstream Python timeout is not a proven end-to-end wall-clock deadline. The current local proxy uses urllib's normal redirect behavior; a hardened implementation shall prohibit unexpected redirects and enforce backend data policies.

### 6.2 Endpoint definitions

| Route | Request | Success / degraded response |
| --- | --- | --- |
| GET /api/status | No body | JSON system status (200) |
| GET /api/models | No body | JSON models array (200); empty array plus error if backend unreachable |
| POST /api/chat | JSON object with model and prompt strings | JSON text field (200) |
| GET / and static assets | Ordinary HTTP | HTML/CSS/JS assets |
| Other /api routes | None | 404 JSON error |

### 6.3 GET /api/status response contract

| Field | Type | Semantics |
| --- | --- | --- |
| runtime | string | Literal nexus-local |
| platform | string | Platform system and release |
| architecture | string | Machine identifier |
| cpus | integer or null | Logical CPU count returned by host API |
| memory_gib | number or null | Physical page count × page size / 2^30, rounded to 2 decimals |
| load_average | array of numbers or null | Conventional 1-, 5-, and 15-minute load averages where available |
| uptime_seconds | number or null | First numeric value of Linux /proc/uptime, if available |

Illustrative response (not actual device telemetry):

```json
{
  "runtime": "nexus-local",
  "platform": "Linux example-release",
  "architecture": "x86_64",
  "cpus": 4,
  "memory_gib": 16.0,
  "load_average": [0.25, 0.18, 0.12],
  "uptime_seconds": 3600.0
}
```

### 6.4 GET /api/models and POST /api/chat contracts

```json
{"models":["example-local-model:latest"]}
```

Names are illustrative. The runtime queries upstream /api/tags and returns names present in the upstream response. On a handled upstream failure:

```json
{"models":[],"error":"Ollama not reachable"}
```

Example request body (model must actually be installed/listed):

```json
{"model":"example-local-model:latest","prompt":"Explain the difference between a CPU and GPU."}
```

The local runtime translates this into upstream /api/chat with one message of role user, stream=false and options.num_predict=1024. It extracts the response message.content. The example below is a response schema illustration, not a recorded model answer.

```json
{"text":"Example model response."}
```

### 6.5 Error and boundary behavior

| HTTP | Current trigger | Proposed hardening |
| --- | --- | --- |
| 400 | Invalid prompt/model input, unlisted model | Consistent validation errors and explicit schema |
| 403 | Disallowed host or origin; POST without a permitted origin | Authentication, exact origin binding, local threat tests |
| 404 | Unrecognized API path | Versioned interface registry |
| 413 | Declared body is empty, invalid-sized or exceeds limit | Distinguish empty/oversize and enforce read deadline |
| 415 | Unexpected content type | Explicit version/media-type contract |
| 502 | Handled upstream or parsing failures | Sanitized messages and categorized failure codes |

These are implemented routes and common handled failures, not an exhaustive response set. Invalid/non-object JSON, malformed headers, incomplete bodies, unexpectedly shaped upstream responses, slow clients and concurrent requests require additional robustness tests. No production authentication, rate limiting, task cancellation, streaming, health supervisor or comprehensive schema enforcement is implemented.

### 6.6 Headers and application boundary

The current runtime sends nosniff, no-referrer, deny-frame and a Content-Security-Policy with same-origin scripts and connections, self plus inline styles, no frame ancestors, no base URI and self form action. JSON responses also send no-store. Static serving should be reviewed for directory listing, symbolic links, unexpected files, and the containment of published assets. No future service SHALL expose user directories or credentials as static content.

## 7. Workspace data specification

Data is origin-scoped browser-local storage. None of the browser objects described here is a durable multi-user database, trusted audit store or schema-migrated enterprise datastore.

| Local key | Stored value | Scope / protection |
| --- | --- | --- |
| nexus-state | Workspace object | Plain JSON, apart from individual encrypted note records |
| nexus-salt | Array of 16 byte values | Public KDF salt, not secret |
| nexus-light | Boolean | Appearance preference |

### 7.1 Workspace object and record glossary

| Field | Current structure |
| --- | --- |
| profile | Balanced, Performance or Efficiency |
| nodes | Array of name string and integer slots |
| rules | Array of name string and finite numeric threshold |
| audit | Array of action string and ISO timestamp; maximum 100 entries |
| vault | Array of iv and data byte arrays; note content encrypted |
| checkpoints | Array of name, timestamp, and snapshot with profile, nodes and rules |

Illustrative empty initial object:

```json
{
  "profile":"Balanced",
  "nodes":[],
  "rules":[],
  "audit":[],
  "vault":[],
  "checkpoints":[]
}
```

### 7.2 Schema evolution requirements

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| DAT-001 | SHALL assign explicit version identifiers to future durable records and validate before use. | II | P | Tst, FT-006 |
| DAT-002 | SHALL preserve data-class boundaries between encrypted notes, diagnostic logs and simulated state. | II | P | Tst, FT-006 |
| DAT-003 | SHALL handle unavailable storage, quota failures, corrupted data, and interrupted writes without representing them as successful persistence. | II | P | Tst, FT-006 |
| DAT-004 | SHALL provide user-controlled export/import with documented integrity checks and restore scope before production adoption. | II | P | Tst, FT-006 |
| DAT-005 | SHALL document retention and deletion policy and avoid promising secure physical erasure that cannot be verified. | II | P | A, FT-006 |

### 7.3 Encryption layout

For the encrypted vault, key material is derived from the UTF-8 encoded passphrase and a random salt using PBKDF2, SHA-256 and 250,000 iterations. The derived AES-GCM key is non-extractable by the Web Crypto interface; each note's text and timestamp are JSON-encoded and encrypted with a fresh 96-bit IV. Authentication tags are included in the Web Crypto encryption result. The stored record is the IV and ciphertext byte arrays. The salt is stored separately.

The storage record is not a substitute for access control over the entire workspace. There is no hardware-bound key, hardware security module, key rotation service or escrow. A same-origin script compromise can access plaintext during unlock. Future KDF and AEAD parameter changes require format versioning and measured migration tests. Do not request users to enter mission-critical secrets during prototyping.

## 8. Algorithms, numerical bounds and research models

### 8.1 ADAPT rule matrix — implemented simulation

| Workload | Recommendation |
| --- | --- |
| General application | CPU |
| AI inference | GPU / NPU if available, CPU fallback |
| Graphics rendering | GPU, CPU fallback |
| Quantum circuit | Classical simulator / external QPU |
| Low-power sensing | CPU / low-power microcontroller |

Profile choices are descriptive priorities, not host controls. In GEN II, choose feasible resources using constraints before ranking with normalized latency, energy, cost, transfer and reliability penalties as proposed in the whitepaper.

Example proposed resource filter (pseudocode):

```text
eligible = []
for resource in inventory:
    if resource.fresh and resource.authorized:
        if compatible(job, resource) and data_policy_allows(job, resource):
            if resource.free_memory >= job.required_memory:
                eligible.append(resource)
if eligible is empty:
    return DEFER_OR_REJECT
return argmin(eligible, estimated_normalized_cost)
```

No privileged scheduler code is included here. Use delegated cgroup resource controls and carefully controlled sched_ext research only after ordinary Linux baseline measurements and laboratory recovery tests [R5, R6].

### 8.2 MESH allocation — implemented simulation

For jobs J and node capacities c[i], the greedy algorithm assigns a[i] = min(J_remaining, c[i]), subtracts a[i], and continues in node inventory order. The final remaining job count must be nonnegative. This preserves total jobs and never exceeds simulated capacity. It does not account for job duration, memory, trust, real concurrency, scheduling fairness or network latency.

Illustrative three-node case: capacities 4, 2 and 5; input 8 jobs; allocations 4, 2 and 2; remaining 0. Input 14 jobs yields 4, 2 and 5; remaining 3.

### 8.3 Quantum probability table — implemented simulation

The displayed computational basis order is 00, 01, 10, 11. The baseline uses q0 as the least-significant bit in these predefined examples.

| Circuit selection | P(00) | P(01) | P(10) | P(11) |
| --- | ---: | ---: | ---: | ---: |
| H on q0 | 0.5 | 0.5 | 0 | 0 |
| Bell pair: H(q0), CNOT(q0,q1) | 0.5 | 0 | 0 | 0.5 |
| X on q1 | 0 | 0 | 1 | 0 |
| H on both qubits | 0.25 | 0.25 | 0.25 | 0.25 |

Pseudo-random sampling uses Math.random(); no cryptographic randomness, deterministic seed or general state-vector gate propagation is promised. Test the sample count sum, zero-support outcomes, deterministic X distribution and statistical tolerance for the remaining circuits.

### 8.4 PHOTON and ECO formulas

```text
Loss_dB = distance_km * attenuation_dB_per_km + other_loss_dB
RX_dBm  = TX_dBm - Loss_dB

Daily_kWh = average_W * daily_hours / 1000
30day_kWh = Daily_kWh * 30
30day_estimate_currency = 30day_kWh * tariff_currency_per_kWh
```

| Input | Accepted numeric range in GEN I |
| --- | --- |
| Photon transmit power | -100 to 100 dBm |
| Photon distance | 0 to 10,000 km |
| Photon attenuation | 0 to 100 dB/km |
| Photon other losses | 0 to 1,000 dB |
| Energy average power | 0 to 100,000 W |
| Daily usage | 0 to 24 hours |
| Energy rate | 0 to 100,000 JPY/kWh |
| Virtual sensor threshold or reading | -100,000,000 to 100,000,000 |

These bounds are UI validation ranges, **not physically plausible operating envelopes or equipment specifications**. The 30-day price estimate excludes other billing charges. A 0 dBm source, 25 km of modeled link, 0.2 dB/km attenuation and 2 dB additional loss yields total loss 7 dB and estimated receiver power -7 dBm. A 65 W device operated 8 hours per day yields 15.6 kWh per 30 days, with estimated cost JPY 499.2 at an illustrative tariff of JPY 32/kWh. Neither is a physical measurement.

### 8.5 Sensor rules and command vocabulary

Sensor results are ALERT if reading >= threshold, NORMAL otherwise. Each configured rule is evaluated against the same supplied virtual reading in the current lab. Rules have no per-device association, sampling, calibration, time filtering or hysteresis.

| Command | Result |
| --- | --- |
| help | Supported command list |
| status | Runtime state, workspace profile, module count |
| show system | Navigate to CORE |
| open known-module | Navigate to known route |
| set profile balanced | Approval request for workspace preference |
| set profile performance | Same, Performance |
| set profile efficiency | Same, Efficiency |
| Any unsupported text | Unsupported command feedback; no shell execution |

## 9. Proposed interface contracts for GEN II–IV

**Everything in this section is a design proposal. None of the following interfaces is an available GEN I endpoint.** Names and schemas are illustrative and require version-controlled implementation and validation.

### 9.1 Capability descriptor

```json
{
  "schema_version": 1,
  "resource_id": "lab-node-a/cpu-0",
  "device_class": "cpu",
  "execution_mode": "local",
  "capabilities": ["general-compute"],
  "available_memory_bytes": 4294967296,
  "observed_at": "2026-12-24T12:00:00Z",
  "health": "healthy",
  "trust_class": "approved-lab",
  "measurement_source": "example-fixture"
}
```

Device classes SHOULD include CPU, GPU, NPU, FPGA, memory tier, quantum simulator, physical QPU, photonic, neuromorphic and external compute. The field execution_mode SHALL distinguish simulation, local hardware and external hardware. The example is a fixture, not a measured node.

### 9.2 Workload request and action proposal

```json
{
  "schema_version": 1,
  "job_id": "example-job-001",
  "operation": "approved_benchmark",
  "resource_class": "cpu",
  "bounds": {
    "deadline_ms": 30000,
    "memory_bytes": 268435456
  },
  "data_class": "synthetic",
  "remote_allowed": false,
  "idempotency_key": "example-run-001",
  "parameters": {
    "benchmark_id": "approved-fixture-01"
  }
}
```

No free-form command, binary path, privileged flag or user-supplied network endpoint should be accepted through an AI proposal. The policy validator SHALL check operation-specific typed schemas, identities, bounds, trust class, user approval and data locality. The broker SHALL preserve checked parameters exactly.

### 9.3 Policy decision and resulting action state

```json
{
  "schema_version": 1,
  "decision_id": "example-decision-001",
  "job_id": "example-job-001",
  "decision": "REQUIRE_HUMAN_APPROVAL",
  "policy_version": "lab-policy-v1",
  "reason_code": "EXECUTION_REQUEST",
  "parameter_digest": "example-digest",
  "expires_at": "2026-12-24T12:02:00Z"
}
```

These example identifiers and digest are placeholders. Real records must use authenticated actor identity, a canonical digest algorithm and serialization, and a bound approval identifier. A denied or expired decision cannot execute. Changed parameters invalidate authorization. A human approval may not override a hard safety or data-isolation constraint.

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Validated: schema passes
    Proposed --> Rejected: invalid
    Validated --> AwaitingApproval: policy requires
    Validated --> Rejected: denied
    Validated --> Authorized: policy allows
    AwaitingApproval --> Authorized: valid approval
    AwaitingApproval --> Rejected: denial / expiry
    Authorized --> Queued: capability issued
    Authorized --> Rejected: expired or changed
    Queued --> Running
    Queued --> Cancelled
    Running --> Completed
    Running --> Failed
    Running --> Cancelled
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]
    Rejected --> [*]
```

Failure, cancellation and reconciliation are explicit states. Avoid treating a cancellation request as proof that a physical or external operation has ceased; require backend acknowledgement or an unknown state. Side-effecting operations cannot be retried blindly.

### 9.4 Future event and interface conventions

| Topic | Proposed mandatory rule |
| --- | --- |
| API evolution | Explicit major version and compatibility policy |
| IDs | Unique opaque job, decision, event and resource identifiers |
| Time | UTC ISO 8601 timestamps, monotonic durations, validity and clock-skew accounting |
| Units | SI-derived units or explicit unit fields; do not mix GiB and GB silently |
| Data mode | MEASURED, SIMULATED, CALCULATED, ESTIMATED or UNAVAILABLE |
| Error | Stable error code, safe message, retryability, correlation ID |
| Provenance | Source version, backend identity, mode and input/output identifiers |
| Privacy | Minimal data fields, explicit data classes and redacted logs |
| Reliability | Bounded retries, idempotent identifiers, cancellation and durable state reconciliation |

## 10. Security engineering controls

### 10.1 Trust levels and assets

Trust boundaries separate browser code, user-local storage, the local HTTP process, Ollama and any model backend. Future boundaries separate authenticated policy, execution broker, hardware driver and remote nodes. Trust does not transitively extend from a loopback URL or from an AI model name.

Protected assets include host configuration, user files, prompts, notes, keys, identity credentials, policy rules, execution leases and measured research results. The system must assume malicious content, incorrect or adversarial model outputs, untrusted local clients, compromised external nodes and supply-chain defects are possible.

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| SEC-001 | SHALL bind local GEN I service only to IPv4 loopback. | I | T | Isp, VT-002 |
| SEC-002 | SHALL reject an unapproved Host or nonempty Origin value. | I | I | Tst, VT-004, VT-022 (foreign Origin tested; Host case pending) |
| SEC-003 | SHALL reject POST requests without an allowlisted Origin. | I | T | Tst, VT-005 |
| SEC-004 | SHALL emit stated browser security headers and no-store for JSON. | I | I | Tst, VT-021 |
| SEC-005 | SHALL limit request bodies, prompt lengths and upstream reads as specified in section 6. | I | I | Tst, VT-022 |
| SEC-006 | SHALL validate operation, actor, resource, data class and exact parameters independently of AI. | II | P | Tst, FT-001 |
| SEC-007 | SHALL use a separate authenticated local service interface and narrowly scoped permissions for any host-changing capability. | II | P | Tst, FT-001 |
| SEC-008 | SHALL prevent unexpected upstream redirects and unauthorized external data egress in restricted offline mode. | II | P | Tst, FT-004 |
| SEC-009 | SHALL enforce maximum concurrency, body/header/read time limits, bounded queues and sanitized errors. | II | P | Tst, FT-004 |
| SEC-010 | SHALL restrict static files to intended build assets and test directory traversal and symbolic-link containment. | II | P | Tst, FT-006 |
| SEC-011 | SHALL perform threat modeling, security code review, adversarial testing and vulnerability tracking before production packaging. | II | P | Isp, FT-006 |
| SEC-012 | SHALL authenticate remote nodes and encrypt communications before remote orchestration. | III | P | Tst, FT-009 |
| SEC-013 | SHALL evaluate post-quantum migration using approved libraries and documented protocol interoperability, not custom cryptographic algorithms. | IV | P | A, FT-010 |

The current implementation checks Host and Origin and restricts chat to a fixed loopback upstream address. It has no separate account authentication, user authorization service, transport encryption or rate limiting. Header checks alone cannot protect against malicious local clients. The current server must remain on loopback and must not be directly exposed to a network.

### 10.2 Authorization categories — proposed

| Operation class | Example | Required disposition |
| --- | --- | --- |
| Read-only metadata | Inspect approved resource summary | Authenticated capability, privacy filter |
| Workspace-local reversible | Preference update or selected checkpoint restore | Clear user feedback, confirmation as appropriate |
| Potentially destructive | Delete persistent data, overwrite a release artifact | Bound explicit approval and verified backup/rollback where available |
| Host configuration | Modify delegated resource limits or start a controlled benchmark | Separate approved capability, safe bounds, audit and recovery |
| Privileged kernel/system action | Load a scheduler or modify security settings | Outside ordinary AI command path; supervised lab procedures only |
| External workload | Transfer approved task to trusted node | Node authentication, data policy, explicit allowed scope |
| Unsupported or safety-critical | Arbitrary shell, autonomous actuator command | Deny; separate certified domain systems required |

### 10.3 Secure development lifecycle

The project SHOULD adopt NIST's Secure Software Development Framework as a process reference [R7]. Maintain a threat model, dependency inventory, SBOM, vulnerability triage, code review, test artifacts and release provenance. Sign releases and validate update integrity before deploying an OS image. Review licenses separately for repository source, base distribution, libraries, drivers and model weights.

## 11. Nonfunctional, reliability and usability objectives

| ID | Requirement | Gen. | Status | Verification |
| --- | --- | --- | --- | --- |
| NFR-001 | SHALL remain usable as a browser research lab without installed models or privileged services. | I | I | D, VT-006 |
| NFR-002 | SHALL distinguish null/unavailable telemetry from measured zero; avoid fabricated values. | I | I | Tst, VT-011 |
| NFR-003 | SHALL handle selected user errors with actionable feedback rather than unsafe execution. | I | I | D, VT-009, VT-022 |
| NFR-004 | SHALL document platform, browser and model compatibility with actual qualification evidence. | II | P | Isp, FT-002 |
| NFR-005 | SHALL test keyboard access, visible focus, meaningful labels, contrast, responsive layouts and reduced-motion considerations. | II | P | D, FT-006 |
| NFR-006 | SHALL report median and p95 latency, throughput, memory and task energy where measurement is feasible. | II | P | A, FT-005 |
| NFR-007 | SHALL establish latency and capacity targets after controlled baseline tests; SHALL NOT publish unmeasured speed claims. | II | P | A, FT-005 |
| NFR-008 | SHALL maintain bounded retries, explicit failed states, verified fallback and recovery procedures. | II | P | Tst, FT-003, FT-007 |
| NFR-009 | SHALL produce reproducible installation and release manifests with version, hashes and known defects. | II | P | Isp, FT-007 |
| NFR-010 | SHALL provide a documented supported configuration and limitations before production use. | III | P | Isp, FT-008 |

### 11.1 Candidate engineering budgets

The following are **illustrative design targets to be ratified after measurement**, not existing system guarantees.

| Attribute | Proposed lab target / measurement approach |
| --- | --- |
| Status endpoint | p95 under 250 ms on nominal unloaded LAB-A for 100 sequential requests; publish hardware and measured distribution |
| Console interaction | Validate navigation and result feedback on target desktop and mobile browsers; set responsiveness threshold after baseline |
| Model inference | Finite per-job deadline, with model-specific latency and output-token targets based on actual provisioning |
| Queues | Start with one simultaneous chat job per local user in hardened prototype; evaluate memory and throughput before increasing |
| User action validation | All prohibited test operations rejected; exact approved parameters preserved |
| Workspace restoration | Exact restoration of scoped state fixture and zero changes to excluded records |
| Scheduling | Report speed/energy/fairness versus default policy with uncertainty and overhead; no universal superiority threshold |
| Recovery | Measure time and data loss in documented injected failure cases; set RTO/RPO by supported deployment class |

RTO and RPO are recovery-time and recovery-point objectives; GEN I has neither a production recovery service nor defined service-level commitments.

## 12. Failure handling and operational safety

| Condition | GEN I behavior / limitation | Target action |
| --- | --- | --- |
| Local runtime absent | Browser lab functions remain available | No invented host state |
| Ollama absent | Models array empty with error; chat cannot be used from UI when none listed | Clear degraded status and troubleshooting |
| Invalid command | Unsupported feedback | Deny unknown operation |
| Incorrect vault password | Decryption failure feedback | Preserve encrypted state; do not overwrite |
| Browser storage quota or corruption | Partial handling, no guarantee of successful save | Transaction-like write validation and explicit error |
| Upstream timeout | Handled inference error where applicable | Deadline, bounded cancellation, sanitized diagnostics |
| Node unreachable | No real nodes in GEN I | Lease expiry, reconcile before retry |
| Unavailable accelerator | Simulation recommends category only | Compatible, authorized fallback or defer |
| Policy service unavailable | No separate service in GEN I | Fail closed for capability execution |
| System update failure | Outside GEN I recovery | VM-tested atomic deployment and rollback |
| Physical sensor anomaly | Virtual threshold result only | Independent device safety controls and stale-data policy |

A future production deployment SHALL retain a manual, tested recovery path independent of model availability. Workspace snapshots cannot restore the OS, model files, audit history or encrypted notes.

## 13. Verification and validation plan

### 13.1 Current observed test evidence

The following five smoke tests were executed successfully during the earlier GEN I upload and rerun successfully on 24 December 2026 while preparing this specification. The three local code/test blob hashes were matched to repository main. They do not require Ollama or physical accelerators.

| Test ID | Existing test | Expected and previously recorded result |
| --- | --- | --- |
| VT-001 | test_console | HTTP 200; console contains project title — passed |
| VT-002 | Local prototype run and loopback configuration | Unprivileged local runtime started; bind source inspected |
| VT-003 | test_telemetry | runtime identifier and CPU/memory fields — passed |
| VT-004 | test_foreign_origin_rejected | HTTP 403 — passed |
| VT-005 | test_post_without_origin_rejected / test_invalid_prompt_rejected (two separate tests) | HTTP 403 / HTTP 400 — both passed |

VT-002 is a configuration/demonstration observation, not a sixth automated test. Five automated tests in total passed. JavaScript syntax was checked in the prior development session and rerun successfully during specification preparation. A browser preview confirmed the module grid and a quantum distribution display; this is not a comprehensive browser test suite.

### 13.2 Additional GEN I acceptance cases — not yet recorded as passed

| Test ID | Procedure and expected acceptance result |
| --- | --- |
| VT-006 | Open hosted browser and local mode. Confirm mode badge, all twelve module links, and absence of real host fields in hosted mode. |
| VT-007 | With Ollama stopped, list models and inspect interface. Expect reachable error and no model answer; other tools remain usable. Then start a nominated local model and verify model names. |
| VT-008 | Submit known model chat and invalid/unlisted model fixtures; confirm a real response for installed model, HTTP 400 for invalid model, bounded failure for upstream error. Confirm backend execution mode separately. |
| VT-009 | Run allowed commands and unknown text; expect navigation/status or safe rejection. Confirm no shell or arbitrary program execution. |
| VT-010 | Cancel and approve profile change, deletion and checkpoint restore. Expect no state change on cancel; only intended state changes on approval. |
| VT-011 | Inject unavailable telemetry fixture. Expect null fields, no invented utilization values, meaningful display. |
| VT-012 | Add 101 known activity events. Expect only 100 most recent and valid JSON export; explicitly verify log is mutable local data. |
| VT-013 | Snapshot profile, virtual nodes and rules; change them, then restore after confirmation. Expect exact original scoped fixture; vault and excluded state unchanged. |
| VT-014 | Select all five ADAPT categories and three priorities. Expect mappings defined in section 8, clear simulation label and no host scheduling actions. |
| VT-015 | Exercise empty mesh, 4/2/5 slot example, overflow, bounds and node removal. Verify capacity and conservation invariants. |
| VT-016 | Encrypt/decrypt known note, lock, reopen, reload, wrong passphrase, modify ciphertext, storage inspection. Expect valid round trip, rejection on modification or incorrect password and no plaintext note persisted in storage. |
| VT-017 | Test each predefined distribution with boundary shot counts. Counts SHALL sum to shots; zero-probability entries SHALL remain zero; X fixture deterministic. For nonzero probabilities use documented binomial statistical tolerance across repeated samples. |
| VT-018 | Use 25 km, 0.2 dB/km, 2 dB extra, 0 dBm transmit. Expect 7 dB and -7 dBm; verify numeric bounds and units. |
| VT-019 | Use 65 W, 8 h and JPY 32/kWh. Expect 0.52 kWh/day, 15.6 kWh/30 days and rounded JPY 499; ensure no host governor changes. |
| VT-020 | Set virtual threshold 70 and evaluate readings 69, 70 and 71. Expect NORMAL, ALERT, ALERT; no real sensor or actuator. |
| VT-021 | Inspect requested headers on HTTP responses. Verify intended CSP, no-referrer, nosniff, frame denial and no-store for JSON. |
| VT-022 | Test oversized bodies, unexpected Host, invalid origins, non-JSON, wrong types, malformed content, slow send and upstream limits. Record actual errors and known gaps; do not claim conformance until fixed and retested. |

### 13.3 Future release acceptance gates

| Gate | Verification criterion | Evidence required |
| --- | --- | --- |
| FT-001 | Independent policy and capability broker rejects malformed, expired, prohibited or parameter-modified actions | Negative and positive test suite; no arbitrary program execution |
| FT-002 | Versioned resource descriptors and measured values remain traceable and correctly labeled | Fixtures, inventory tests, measurement logs |
| FT-003 | Placement respects all hard constraints and falls back only to authorized compatible resources | Constraint and chaos tests |
| FT-004 | Live inference works within configured limits, including enforced offline profile | Real local model tests, network egress validation and timeout/load results |
| FT-005 | Adaptive and energy research meets predeclared benchmark protocol | Reproducible comparative measurements, overhead and uncertainty |
| FT-006 | Secure application engineering and state management review complete | Audit/storage, fault, accessibility and vulnerability evidence |
| FT-007 | Package and deployment recover across controlled failures | VM install/upgrade/rollback reports and source provenance |
| FT-008 | Linux distribution image reproducible and bootable on stated target | Signed image manifest, VM/target boot tests and recovery procedure |
| FT-009 | Distributed node and job handling authenticated, isolated, quota-limited and reconciled | Node revocation, network partition, duplicate execution and privacy tests |
| FT-010 | Quantum simulator semantics and optional hardware results verified | Known reference distributions, seeding, backend details and independent measurements |
| FT-011 | Photonic adapter experiments validated against relevant device specifications | Calibration, optical loss, compute and transfer evidence |
| FT-012 | Sensor integration validated without general-AI safety-critical actuation | Identity, units, freshness, anomaly and independent safety review |

### 13.4 Engineering traceability and defect reporting

Every failed requirement SHALL have a defect identifier, reproduction steps, expected/actual behavior, scope, severity, owner and retest evidence. Verify the exact documented configuration; avoid marking a requirement passed based only on static inspection when its verification method is behavioral. Report untested, failed, blocked, simulated and passed states separately.

Use test data that is synthetic or explicitly approved for research. Do not include personal notes, prompts, credentials or private model data in public logs or screenshots.

## 14. Build, deployment and maintenance procedure

### 14.1 GEN I source deployment

```bash
git clone https://github.com/nickjaimes/QUENNE-NEXUS-OS-.git
cd QUENNE-NEXUS-OS-
python3 server.py
```

Open http://127.0.0.1:8765 in a modern browser. Stop with Ctrl+C. On a nominated lab system, install Ollama using the official vendor documentation [R3]; select an appropriate independently authorized model and start the locally configured service. Do not modify OS security settings merely to make the demo appear functional.

```bash
python3 -m unittest discover -s tests -v
node --check web/app.js
```

The second command is optional when Node.js is installed. Before committing changes, record actual Python, Node.js, Linux, browser and Ollama versions; avoid implying unsupported compatibility. Do not commit models, vault ciphertext, API credentials, private logs, caches or environment files containing secrets.

### 14.2 Proposed packaging and release checklist

- Source commit, release identifier, change history and requirement status matrix.
- Dependency inventory/SBOM and license review.
- Static analysis, unit tests, integration tests, browser tests and documented negative cases.
- Approved security review and risk register with known limitations.
- Reproducible distribution build and SHA-256 manifest.
- Signatures and provenance verification for distributed artifacts.
- Install, upgrade, rollback and data migration checks on named target platforms.
- User-facing instructions and release notes that identify any unimplemented features.
- Independent confirmation before advertising readiness for production environments.

A Linux image SHALL be treated as a separate engineering deliverable with documented base distribution and version, boot method, partition/data persistence behavior, architecture, supported drivers, upgrade mechanism and recovery process. No GEN I bootable ISO or installation image exists.

### 14.3 Configuration and change management

Use a versioned Git branch and reviews for material behavior changes. Proposed new components SHOULD be decoupled and introduced incrementally, with clear test evidence. Update both the whitepaper and this specification when their scope, interfaces or implemented status changes. Preserve identifiers for historical traceability and annotate deprecated requirements rather than reassigning them. The public repository currently has no selected software license. The owner must approve licensing before broader redistribution or external contribution policy is established.

## 15. Engineering work breakdown and milestone deliverables

| Milestone | Work package | Exit evidence |
| --- | --- | --- |
| GEN I.1 | Verify real local Ollama execution and label remote model modes | VT-007, VT-008 actual results and known limits |
| GEN I.2 | Browser regression, vault and workspace verification | VT-006, VT-009–020 suite and defect register |
| GEN II.1 | Typed data schemas, authenticated service and policy broker | FT-001, FT-002, FT-004 |
| GEN II.2 | Safe user-space workload experiments and energy metering | FT-003, FT-005 |
| GEN II.3 | Secure storage/audit, recovery and package engineering | FT-006, FT-007 |
| GEN III.1 | Authenticated network node registry and bounded distributed dispatch | FT-009 |
| GEN III.2 | Hardware adapters and testable Linux image | FT-008 plus device-specific qualification |
| GEN III.3 | Authenticated sensor interface | FT-012 |
| GEN IV.1 | General quantum simulator and backend contract | FT-010 |
| GEN IV.2 | Photonic and neuromorphic exploratory adapters | FT-011, device-specific measurement and review |

No milestone is a delivery commitment. Funding, hardware availability, engineering staffing, security findings and benchmark results will determine timing and whether a milestone continues.

## 16. Engineering risk register and design decisions

| Risk ID | Risk | Severity (proposed) | Engineering response |
| --- | --- | --- | --- |
| RSK-01 | Browser/local process compromise | High | Harden server boundary and unlocked storage; validate identity |
| RSK-02 | Model executes remotely despite local URL | High | Explicit backend classification, egress control, privacy tests |
| RSK-03 | Prompt injection or untrusted plan | High | Typed capability broker, validation, human accountability |
| RSK-04 | Unbounded requests or resource exhaustion | High | Rate limits, finite deadlines, quotas and cancellation |
| RSK-05 | Incomplete or corrupted snapshots | Medium | Schema validation, atomic persistence, backup tests |
| RSK-06 | Unsupported hardware or driver behavior | High | Publish compatibility and provenance; safe fallback |
| RSK-07 | AI orchestration degrades performance | Medium | Benchmark direct/static/default policies and reject unjustified overhead |
| RSK-08 | Distributed retries duplicate side effects | High | Idempotency, lease reconciliation and authenticated job status |
| RSK-09 | Quantum/photonic simulation misrepresented | High | Mandatory mode labels, scientific review and traceable datasets |
| RSK-10 | Premature production or safety-critical use | High | Prevent unsupported claims, independent qualification requirements |
| RSK-11 | Licensing uncertainty | Medium | Owner-approved licensing and component inventory |
| RSK-12 | Hardware and staffing not available | Medium | Stage-gated, lab-first technical milestones |

### Design decisions

- **DD-001:** Preserve upstream Linux; use an unprivileged research runtime first.
- **DD-002:** Keep autonomous language-model generation separate from action authorization.
- **DD-003:** Keep the hosted console outside host system control.
- **DD-004:** Prefer local execution with explicit data policy; do not infer offline status from loopback.
- **DD-005:** Use simulation for emerging resources until backend-specific measurements are possible.
- **DD-006:** Favor measured improvement and recovery evidence over speculative performance promises.
- **DD-007:** Public documentation is not a guarantee of a production-ready OS or independently reviewed security.

## 17. References

- **[R1] Python documentation, http.server:** https://docs.python.org/3/library/http.server.html
- **[R2] Ollama API reference (upstream repository):** https://github.com/ollama/ollama/blob/main/docs/api.md
- **[R3] Ollama quickstart, local model configuration:** https://docs.ollama.com/quickstart
- **[R4] W3C Web Cryptography API Level 2 (working draft; algorithm definitions):** https://www.w3.org/TR/2026/WD-webcrypto-2-20261216/
- **[R5] Linux Kernel Documentation, Control Group v2:** https://docs.kernel.org/admin-guide/cgroup-v2.html
- **[R6] Linux Kernel Documentation, Extensible Scheduler Class:** https://docs.kernel.org/scheduler/sched-ext.html
- **[R7] NIST SP 800-218, Secure Software Development Framework v1.1:** https://csrc.nist.gov/pubs/sp/800/218/final
- **[R8] QUENNE NEXUS OS Technical Whitepaper QRI-NEXUS-WP-001 Rev 1.0:** [Repository document](QUENNE-NEXUS-OS-TECHNICAL-WHITEPAPER.md)
- **[R9] GEN I architecture and roadmap:** [Architecture](ARCHITECTURE.md) · [Roadmap](ROADMAP.md)

The upstream references inform engineering proposals; they are not certifications, product endorsements or evidence that NEXUS implements upstream capabilities. Pin relevant versions in future release qualification.

---

**QRI-NEXUS-ENG-001 · Revision 1.0**  
**QUENNE NEXUS OS — Engineering and Technical Specifications**  
QUENNE Research Institute | Japan | GEN I Foundation

**Engineering commitment:** Define it precisely. Implement it incrementally. Verify it independently. Report it honestly.

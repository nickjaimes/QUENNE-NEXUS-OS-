# QUENNE NEXUS OS
## Adaptive Hybrid Intelligence Operating System
### Technical Whitepaper — Revision 1.0

| Document control | Details |
| --- | --- |
| Document identifier | QRI-NEXUS-WP-001 |
| Project | QUENNE NEXUS OS |
| Research program | Adaptive Hybrid Intelligence (AHI) |
| Institution | QUENNE Research Institute — Japan |
| Project founder | Nicolas E. Santiago |
| Date | 24 December 2026 (JST) |
| Prototype baseline | GEN I — Foundation, v0.1.0 |
| Publication status | Public research whitepaper; proposed architecture, not a certified product |
| Repository | [nickjaimes/QUENNE-NEXUS-OS-](https://github.com/nickjaimes/QUENNE-NEXUS-OS-) |

> **Research vision:** Transform conventional operating-system resource management into governed coordination of computing intelligence, without sacrificing Linux's established protection boundaries or human control.

**Status notice:** GEN I has a user-space runtime, browser console, application-level safeguards, local model integration and several research simulations. It is not a replacement Linux kernel, bootable operating system distribution, production security platform, autonomous robotics controller or hardware-backed quantum computer. Live Ollama inference has not yet been verified in the development environment. Future architectural elements are explicitly identified as proposals. No independent peer review, certification or performance superiority is claimed.

## Contents

1. Executive summary
2. Research context, hypothesis and scope
3. System principles and requirements
4. Reference architecture and trust boundaries
5. GEN I implementation and interface specification
6. Twelve subsystem specifications
7. Adaptive resource orchestration
8. Intelligence and model lifecycle
9. Hybrid hardware and scientific computing
10. Distributed computing, edge and sensor integration
11. Security, privacy and governance
12. Reliability and observability
13. Deployment and engineering practices
14. Verification and benchmark program
15. Development milestones and acceptance gates
16. Limitations, risks and research ethics
17. Conclusion
18. References and source traceability
19. Glossary

---

## 1. Executive summary

Linux already coordinates processes, memory, devices, storage, security and communication. The QUENNE NEXUS OS research program asks whether a separate, constrained intelligence plane can make those services easier to operate and optimize across heterogeneous hardware, while maintaining the deterministic mechanisms and policy enforcement provided by the existing operating system.

The proposed architecture is divided into a conventional execution substrate, a policy-controlled orchestration plane, an intelligent human interface, and optional hardware and network backends. A language model may assist with interpretation, planning, documentation and recommendations; it must not itself constitute the security boundary or gain unrestricted authority to operate the host.

GEN I demonstrates this approach through a modest, intentionally unprivileged implementation. The Python runtime reads selected host information and proxies a limited model-listing and chat interface to an Ollama service on loopback. The browser provides twelve independent research modules. It includes encrypted notes, local activity logging, recovery of workspace settings, predefined quantum-measurement sampling, and several computational models. A separately hosted copy provides a browser lab, not access to the visitor's operating system.

The long-term research hypothesis is that hardware-aware, evidence-driven coordination can improve workload selection, operational usability, recovery time, privacy, or energy efficiency for well-defined classes of workloads. This hypothesis is testable only against controlled baselines; no speedup, energy savings, security advantage or quantum advantage has yet been demonstrated.

The project's technical priorities are, in order: safe and reproducible execution; verifiable local inference; controlled resource experiments; authenticated distributed services; and genuine specialized-hardware integration where available.

## 2. Research context, hypothesis and scope

### 2.1 Motivation

Increasingly diverse computing platforms combine general-purpose processors with graphics processors, AI accelerators, reconfigurable logic and specialized memory. Applications can have incompatible requirements for latency, capacity, power, locality, security and cost. A user may need to coordinate a desktop, edge systems and external computational services without manually managing every underlying interface.

Linux provides useful foundations for this exploration. The control-group v2 interface offers resource-management mechanisms [R1]. The extensible scheduler permits programmable scheduling research under documented kernel constraints [R2]. Heterogeneous Memory Management and Compute Express Link illustrate the opportunities and complexity involved in coordinating device and host memory [R3, R4]. Atomic Linux deployments illustrate a potential direction for controlled upgrades and rollback [R5].

These are upstream technologies, not QUENNE inventions. NEXUS proposes to integrate selected mechanisms incrementally, not replace or duplicate them, and does not imply compatibility with any device merely because it is supported by Linux.

### 2.2 Primary hypothesis

For selected workloads, a policy-governed coordinator that combines measured system state, hardware capability information and workload constraints can make better placement or operational decisions than static heuristics, **if** its overhead, risk and data-transfer costs remain controlled.

A secondary hypothesis is that a restricted conversational interface can improve administrative task completion and comprehension without increasing unsafe actions or exposing additional sensitive data. Both hypotheses may be disproved by controlled experiments, and the project should retain simpler mechanisms wherever they perform better.

### 2.3 Scope

In scope:

- Local and user-authorized inference, model routing and assistant interfaces.
- Hardware inventory, telemetry and policy-based workload placement.
- Recoverable workspace state, auditable human approvals and deployment safety.
- Private user knowledge management with explicit trust boundaries.
- Simulation and laboratory integration of classical and specialized compute resources.
- Deliberately constrained distributed, edge and sensor experiments.

Out of scope for GEN I:

- Bootloader, custom kernel, kernel scheduler modifications and host-wide self-healing.
- Unrestricted natural-language shell execution and autonomous privileged changes.
- Global firewall, antivirus, endpoint detection and response, or safety-certified controls.
- True multi-node workload execution, physical sensors, robotic actuators and accelerator drivers.
- Quantum, neuromorphic and photonic hardware execution.
- Production multi-user services, secrets management, commercial service-level guarantees, and any claim of quantum advantage.

## 3. System principles and requirements

### 3.1 Design principles

1. **Linux first.** Preserve upstream kernel semantics, supported drivers and normal platform isolation.
2. **Least privilege.** Give each process only the permissions necessary to perform its stated function.
3. **Policy before execution.** Treat every AI suggestion as untrusted data; validate structured requests independently.
4. **Local-first, not local-by-assumption.** Prefer compatible local models; any remote inference or data egress must be separately identified and approved.
5. **Measured adaptation.** Base resource decisions on explicit capabilities and measured outcomes, rather than claims of general intelligence.
6. **Safe fallback.** Maintain a conventional execution path when model, policy, device or network services fail.
7. **Human authority.** Require clear approval for material changes, with documented scope, consequences and recovery options.
8. **Evidence integrity.** Label measurements, calculations, simulations, forecasts and planned features separately.
9. **Modularity and portability.** Define stable conceptual interfaces between policy, inference, hardware, storage and user experience.
10. **Operational transparency.** Provide accessible state, errors, logs and limitations; never conceal uncertainty behind an AI response.

### 3.2 Functional requirements and present fulfillment

| ID | Requirement | GEN I evidence |
| --- | --- | --- |
| FR-01 | Read system metadata without root | Local API implemented and smoke-tested |
| FR-02 | Discover available model identifiers | Loopback Ollama tags integration implemented; offline case observed |
| FR-03 | Submit a bounded model chat request | API implemented and invalid-input test passed; live inference pending |
| FR-04 | Restrict interactive commands | Browser command vocabulary implemented; no shell route |
| FR-05 | Maintain user-controlled knowledge entries | Browser encryption and decryption implemented; full browser regression testing pending |
| FR-06 | Record workspace operations | Local event list and JSON export implemented |
| FR-07 | Recover selected workspace settings | Profile, virtual node and sensor-rule snapshots implemented |
| FR-08 | Recommend a device category | Deterministic lookup-based simulation |
| FR-09 | Demonstrate virtual resource allocation | Simulated node slots and jobs |
| FR-10 | Demonstrate basic scientific models | Quantum probability sampling, optical budget and energy calculations |
| FR-11 | Distinguish execution modes | Local runtime and browser lab indicators |
| FR-12 | Integrate physical devices across nodes | Future research; no GEN I execution |

### 3.3 Non-functional requirements

The target architecture shall emphasize bounded requests, predictable failure handling, compatibility with supported Linux platforms, traceable decision provenance, documented data retention, and graceful degradation. Accessibility and reproducibility are release quality attributes. Numerical performance targets are not asserted before establishing device-specific baselines.

## 4. Reference architecture and trust boundaries

### 4.1 GEN I deployed architecture

```mermaid
flowchart TD
    U["Human operator"]
    B["Browser console — 12 modules"]
    S["Browser-local state and encrypted notes"]
    L["Local Python HTTP runtime<br/>127.0.0.1:8765"]
    H["Read-only platform information"]
    O["Ollama HTTP service<br/>127.0.0.1:11434"]
    M["Configured model backend"]
    U --> B
    B <--> S
    B -->|"Same-origin HTTP in local mode"| L
    L --> H
    L -->|"Model discovery and bounded chat"| O
    O --> M
```

The hosted browser lab omits L, H and O and has no direct host-control capability. Its storage, simulations and calculators execute locally in the browser. The local runtime is a separate installation. A model backend configured through Ollama may have its own behavior and data flows; a loopback endpoint alone does not establish that inference never leaves the machine.

### 4.2 Proposed target architecture

```mermaid
flowchart TB
    UI["Human interface and applications"]
    AI["Intelligence plane<br/>Model router · assistant · proposer"]
    P["Policy decision and approval plane"]
    E["Execution broker<br/>Capability-scoped adapters"]
    OBS["Telemetry and evidence plane"]
    STORE["Knowledge and state plane"]
    K["Upstream Linux<br/>Kernel · drivers · isolation · scheduling"]
    C["CPU · GPU · NPU · FPGA"]
    X["Authenticated edge / external compute"]
    Q["Quantum · photonic · neuromorphic adapters"]

    UI --> AI
    AI -->|"Typed proposals, not authority"| P
    P -->|"Approved structured requests"| E
    UI -->|"Human confirmation"| P
    OBS --> AI
    E --> OBS
    AI <--> STORE
    E --> K
    K --> C
    E --> X
    E --> Q
```

This target diagram describes conceptual service boundaries and future work. GEN I does not yet contain a separate authenticated policy daemon, execution broker, unified hardware driver abstraction or external-node controller.

### 4.3 Proposed interface contracts

| Plane | Inputs | Outputs | Trust boundary |
| --- | --- | --- | --- |
| Intelligence | User request, filtered telemetry, authorized context | Typed plan or explanation | Cannot authorize itself |
| Policy | Plan, identity, capabilities, local rules, risk | Allow, deny, require approval | Independent of model output |
| Execution | Approved request, deadline, idempotency identifier | Result, bounded error, event record | Permission-scoped adapters |
| Telemetry | Resource counters, structured events | Timestamped samples, health state | Read-only acquisition where possible |
| State | Explicitly allowed records | Versioned checkpoint, retrieval result | Authentication and data segregation |
| Hardware | Supported workload and compatible resource | Execution result, measurements | Driver and vendor isolation |
| External | Authorized task and data policy | Result tagged by execution mode | Authenticated transport, privacy controls |

The preferred initial architecture uses separate user-space services rather than integrating a model into privileged kernel code. CPU capacity, timeouts, memory constraints and failure policies remain explicit mechanisms.

## 5. GEN I implementation and interface specification

### 5.1 Stack and repository layout

GEN I uses Python 3.9+ standard-library HTTP facilities, vanilla JavaScript, CSS and HTML, browser localStorage and Web Crypto. Ollama is a separately installed optional service. The browser requires JavaScript and, for encrypted vault operations, access to the Web Crypto API in an eligible secure context.

| Repository component | Purpose |
| --- | --- |
| [server.py](../server.py) | Loopback HTTP runtime, telemetry and Ollama proxy |
| [web/index.html](../web/index.html) | Console structure and approval dialog |
| [web/style.css](../web/style.css) | Responsive desktop-inspired theme and layout |
| [web/app.js](../web/app.js) | Module behavior, local data and simulations |
| [tests/test_runtime.py](../tests/test_runtime.py) | Five automated loopback smoke tests |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Existing engineering boundary |
| [ROADMAP.md](ROADMAP.md) | Existing generation-level milestones |

The project has no third-party Python runtime package dependencies. The browser lab and local interface share the core frontend implementation. This reduces teaching and deployment complexity; it does not establish production scalability.

### 5.2 Current HTTP API

The server listens on IPv4 loopback port 8765. Supported host headers are the expected localhost or loopback address with the configured port; an origin header, when supplied, must match the allowlist. POST requests additionally require an allowed origin.

| Method and path | Request body | Success response |
| --- | --- | --- |
| GET /api/status | None | runtime, platform, architecture, cpus, memory_gib, load_average, uptime_seconds |
| GET /api/models | None | models array; when Ollama is unavailable, an empty array and error text |
| POST /api/chat | JSON with model and prompt strings | text string |
| GET / | None | Browser interface and associated static assets |

Availability differs by platform: physical memory and uptime may be unavailable; the reported logical CPU count and load averages are not measurements of CPU utilization or accelerator availability. The implementation uses non-streaming Ollama requests, model-list membership checking and fixed upstream port 11434 [R6].

### 5.3 Protocol bounds and failure behavior

| Parameter | Implemented value |
| --- | --- |
| Maximum declared POST body length | 65,536 bytes |
| Prompt length | 1 to 16,000 characters |
| Upstream read bound | 8,000,000 bytes |
| Model discovery request timeout | 5 seconds |
| Chat upstream timeout | 180 seconds |
| Requested model output limit | 1,024 tokens (num_predict option) |
| Transport binding | 127.0.0.1 |

Observed and coded error responses include 403 for disallowed host/origin; 404 for unknown API routes; 413 for empty or oversized request bodies; 415 for non-JSON request types; 400 for invalid prompts or unlisted model names; and 502 for handled upstream or parsing failures. Generic server errors remain possible. The runtime is a prototype without a separate session-authentication system, rate limiter, full request schema validator, request cancellation subsystem or production reverse proxy.

### 5.4 Workspace persistence

The browser stores a shared workspace object containing profile, node inventory, sensor rules, activity records, vault ciphertext records and checkpoints. Vault salt and appearance preferences use separate storage keys. The activity list retains up to 100 recent events, and can be exported as JSON. Checkpoints preserve only a selected configuration subset; they are not backups of files or notes. Browser storage depends on the origin, browser profile, quota and user settings.

## 6. Twelve subsystem specifications

| Subsystem | Current GEN I function | Target research direction |
| --- | --- | --- |
| **NEXUS CORE** | Read-only local host summary; browser metadata fallback | Typed hardware inventory, sampling, diagnostics, platform adapters |
| **NEXUS MIND** | Model discovery and bounded chat through loopback Ollama | Model policies, routing, resource budgets, evaluation and consented external services |
| **NEXUS ADAPT** | Rule-based placement recommendations | Constraint-aware resource policy, measured scheduler experimentation |
| **NEXUS SHIELD** | Application-level action confirmation and editable local activity log | Independent authorization, isolation, verifiable audit, least-privilege broker |
| **NEXUS HEAL** | Workspace diagnostics and selected setting snapshots | Validated health probes, recoverable deployments and fault injection |
| **NEXUS MESH** | Virtual node inventory, slot-based job allocation | Authenticated node identities, isolated jobs, retry, replication and quotas |
| **NEXUS MEMORY** | Encrypted user-entered notes in browser storage | Data classifications, encrypted versioned storage, retrieval governance and backup |
| **NEXUS QUANTUM** | Sampling from four predefined two-qubit distributions | General circuit simulation, backend validation and optional external QPU adapters |
| **NEXUS PHOTON** | Optical link-budget calculation | Photonic workload and interface experiments with actual devices |
| **NEXUS ECO** | Energy/cost estimates and workspace preference | Metered energy profiling, thermal constraints and measured policy experiments |
| **NEXUS SENSE** | Virtual threshold rules against a supplied reading | Authenticated sensors, timestamp validation, event processing and isolated simulation |
| **NEXUS COMMAND** | Restricted deterministic command parser | Typed intent routing, explanation and safe confirmation workflow |

### 6.1 CORE, MIND and COMMAND

CORE provides a system summary. MIND displays known model identifiers only when the local runtime is detected and accepts bounded prompts. It does not automatically run generated commands. COMMAND supports a documented vocabulary: help, status, show system, open a known module, and set profile to a known setting, with explicit confirmation for profile changes. It does not yet use an LLM for semantic intent routing and does not execute arbitrary programs.

### 6.2 SHIELD, HEAL and MEMORY

SHIELD requests confirmation for selected workspace operations and records recent events. It does not enforce host policy or provide tamper-proof audit. HEAL can recover a workspace profile, simulated nodes and virtual sensor rules using a named snapshot; it does not restore the operating system or encrypted notes. MEMORY derives an AES-256-GCM key from a user-supplied passphrase, a random 16-byte salt, PBKDF2-HMAC-SHA256 and 250,000 iterations. The browser generates a fresh 12-byte random IV for each encryption. Plaintext and the derived key are held in application memory while unlocked. Encryption and authentication use Web Crypto primitives [R7]; the design is not independently audited.

### 6.3 ADAPT, MESH and ECO

ADAPT maps five workload categories to a predefined suggested device class, taking a user-selected priority as descriptive policy. MESH assigns equal-sized fictional jobs greedily in inventory order, up to each node's integer slot capacity. ECO stores a workspace-only profile and computes energy and estimated electricity cost from user-provided power, hours and price. None changes a host scheduling policy, power governor or distributed runtime.

### 6.4 QUANTUM, PHOTON and SENSE

QUANTUM samples ideal predefined probability vectors for H on the least significant qubit, X on the other qubit, H on both qubits and a Bell-state circuit. It is not a general gate simulator. PHOTON calculates link attenuation and estimated receiver power; it does not simulate optical neural networks, fabricate photonic devices or measure hardware. SENSE checks a supplied virtual reading against user-defined thresholds; it is not a live sensor or actuator-control system.

## 7. Adaptive resource orchestration

### 7.1 Proposed workload and device model

Each future workload should declare a unique identifier, compatible execution backend, estimated input size, memory footprint, maximum latency, throughput objective, energy budget, data classification, locality restrictions, retry behavior and cancellation policy. Resource descriptors should include supported runtimes, available capacity, health, trust identity, memory and transfer constraints and whether measurements are current.

Separate hard feasibility constraints from soft optimization preferences. For example, a confidential job cannot be assigned to a remote or unapproved accelerator regardless of a predicted performance advantage. A device whose available memory is inadequate is infeasible, not merely expensive.

### 7.2 Proposed objective function

For a feasible workload–device pair, a simple initial cost function may be expressed as:

```text
J(w,d) = a L_norm(w,d) + b E_norm(w,d)
       + c C_norm(w,d) + e T_norm(w,d)
       + f R_norm(w,d)
```

- L: predicted completion latency, including queueing.
- E: predicted energy consumed.
- C: estimated financial or resource cost.
- T: transfer overhead, or a separately normalized penalty if not already accounted for in L.
- R: uncertainty and non-safety reliability penalty.
- a, b, c, e, f: nonnegative profile weights defined and recorded before experiments.

Use normalized, comparable quantities and avoid double-counting transfer costs. Hard security, compatibility and safety constraints must be checked separately and cannot be traded away by changing a weight.

For feasible device set D(w), choose the device minimizing J. When telemetry is missing or stale, use a conservative static fallback or mark the workload as unassignable. Any speculative model must be calibrated on measured workload classes and monitored for prediction error. This is a proposed algorithm, **not GEN I behavior or a measured improvement**.

### 7.3 Control loop

```mermaid
flowchart LR
    A["Observe fresh telemetry"] --> B["Describe workload"]
    B --> C["Filter infeasible devices"]
    C --> D["Rank with explicit cost"]
    D --> E["Policy and approval"]
    E --> F["Execute through bounded adapter"]
    F --> G["Measure result and overhead"]
    G --> A
    C --> H["No safe device: defer or reject"]
    E --> H
```

In GEN II experiments, start with safe user-space queue management and delegated resource controls, compare with operating-system defaults, and only then investigate Linux sched_ext [R1, R2]. Kernel-level experiments must be confined to dedicated laboratory systems or VMs, with watchdogs, system recovery and an explicit rollback plan. An AI system must not directly generate and load arbitrary kernel programs.

## 8. Intelligence and model lifecycle

### 8.1 Proposed governed inference pipeline

A future model router should maintain a registry of model identity, version, source, licensing, local or remote execution mode, context constraints, estimated memory requirements, permitted data categories and evaluation status. The router should select from provisioned and authorized models, refuse incompatible data transfers and enforce explicit quotas. Local-first inference is a design preference, not a guarantee that every model can execute on every platform.

GEN I currently queries an Ollama instance and forwards a single user message through a fixed upstream chat route. It does not implement model orchestration across GPU, NPU or multiple providers; it trusts the configured local Ollama service and cannot ensure that a listed model is entirely offline. A future offline profile should explicitly disallow remote-capable models and be validated with network egress controls. Model identifiers by themselves are not a reliable remote-execution classification.

### 8.2 Separation of model and authority

The intelligence service should produce typed data, not executable shell syntax. A proposed action schema would contain an approved operation name, constrained arguments, user identity, reason, risk category, deadline, policy version and correlation identifier. The policy service validates the schema, checks permissions, requests confirmation where necessary, and passes only a bounded operation capability to the executor.

Human-approved parameters must be the actual parameters executed; material changes require a new authorization. Model output, downloaded documents, prompt-injection text, sensor inputs and external results are untrusted. High-risk or unknown operations must fail closed.

### 8.3 Model performance and quality gates

Evaluate model accuracy on a defined task set, refusal behavior for out-of-scope requests, latency, throughput, peak memory, energy per completed task, and the proportion of invalid or unsupported action proposals. Include adversarial content, conflicting instructions, malformed output and model unavailability. Measure whether any natural-language interface improves safe task completion relative to direct controls. Do not use model confidence alone as a proxy for correctness or authorization.

## 9. Hybrid hardware and scientific computing

### 9.1 Proposed adapter matrix

| Resource | Candidate role | GEN I status | Required validation |
| --- | --- | --- | --- |
| CPU | General execution and fallback | Logical count reported | Workload baseline, sustained throughput and resource limits |
| GPU | Parallel work and inference | Suggested only | Driver/runtime discovery, memory and energy benchmarks |
| NPU | Specialized inference | Suggested only | Vendor runtime, supported operators, fallback and isolation |
| FPGA | Reconfigurable acceleration | Proposed | Trusted bitstream lifecycle and compatible interface |
| CXL memory | Expanded or tiered memory | Proposed | Compatible platform and measured latency/bandwidth |
| Neuromorphic | Event-oriented experiments | Proposed | Supported hardware or explicit simulator, timing validation |
| QPU | Quantum circuit backend | Not connected | Backend capability, transpilation, error and execution provenance |
| Photonic | Optical/accelerator experiments | Link calculation only | Device specifications, calibration, measured transfer/compute behavior |

No single common adapter guarantees interchangeable performance or memory semantics. Linux HMM and CXL illustrate possible upstream support for heterogeneous memory, subject to configuration and device restrictions [R3, R4]. Hardware availability, vendor drivers, firmware, DMA isolation, thermal and power limits must be validated per configuration. Do not claim NEXUS is a new hardware architecture.

### 9.2 Quantum research model

For an ideal two-qubit Bell state, the state and computational-basis probabilities are:

```text
|Phi+> = (|00> + |11>) / sqrt(2)
P(00) = P(11) = 1/2; P(01) = P(10) = 0
```

GEN I samples these probabilities with a conventional random number generator; it does not propagate complex amplitudes or simulate noise. For N shots drawn independently with probability p, the expected count is Np and the binomial standard deviation is sqrt(Np(1-p)). Appropriately sized statistical tolerance is necessary; exact 50/50 counts are not expected on every run. The lab's output is a classical educational simulation, not a QPU measurement or proof of quantum advantage.

GEN IV should add a genuine circuit simulator with documented qubit ordering, unitary operations, measurement semantics, reproducible optional seeds and reference-vector tests. Hardware adapters would separately validate gate sets, connectivity, shot limits, calibration, cost, credentials, queue times, noise, and returned measurement counts. A quantum result must identify its execution backend and mode.

### 9.3 Photonic research model

The current optical budget calculator evaluates:

```text
Loss_total_dB = distance_km × attenuation_dB_per_km + other_losses_dB
Receiver_power_dBm = Transmitter_power_dBm - Loss_total_dB
```

Illustrative inputs of 0 dBm transmitter power, 25 km of fiber, 0.2 dB/km attenuation and 2 dB of other losses produce a 7 dB estimated loss and -7 dBm receiver power. This is an illustrative calculation, not a measured result. Real design must include specifications, margin, wavelength, connector losses, receiver sensitivity, and engineering validation. It does not measure photonic processor throughput or energy.

### 9.4 Energy accounting

With average input power W in watts, daily usage h in hours and tariff r in currency per kWh:

```text
E_daily_kWh = W × h / 1000
E_30day_kWh = 30 × E_daily_kWh
Estimated_cost_30day = r × E_30day_kWh
```

For illustrative values of 65 W and 8 hours/day, the estimate is 0.52 kWh/day, 15.6 kWh per 30 days, and approximately JPY 499 at JPY 32/kWh before other applicable charges. This is not an actual current electricity rate or measured hardware consumption. For future benchmarking, measure energy of completed tasks and normalize by workload, recording measurement boundaries, meter accuracy and idle energy separately.

## 10. Distributed computing, edge and sensor integration

GEN I MESH does not discover, authenticate or communicate with machines. It simulates integer slot allocation. For each virtual node i with capacity c_i, assign a_i = min(c_i, remaining_jobs), update the remainder and proceed in stored order. This is suitable for demonstrating inventory limits but lacks scheduling fairness, job heterogeneity, failure handling, network latency and actual execution.

A proposed GEN III mesh requires a registry of independently authenticated nodes, capability negotiation, certificate rotation, bounded job payloads, encrypted transport, workload sandboxing, quotas and health checks. Jobs should be assigned through leases and idempotency identifiers. Expired leases must not silently cause duplicate non-idempotent side effects. A failed node should be marked unavailable rather than treated as a working capacity source.

Data locality and consent must be checked before transferring workloads or model context. Never expose the GEN I loopback server directly to a LAN or internet as a distributed-compute service.

SENSE currently evaluates whether a virtual reading meets or exceeds a specified threshold. Proposed edge experiments must define sensor identity, measurement units, calibration, timestamps, quality indicators, stale-data rules and missing-data behavior. Physical robots, drones and industrial actuators require a separate safety system, qualified operators, emergency stops, and domain-specific verification. NEXUS should have no unbounded direct control over such equipment.

## 11. Security, privacy and governance

### 11.1 Threat model

Protected assets include host integrity, user notes and prompts, model files, policy decisions, credentials, execution resources and future network trust identities. Threat actors include malicious web content, local untrusted processes, compromised browser scripts or dependencies, unauthorized nodes, prompt-injection input and compromised model backends.

| Threat | Current mitigation / limitation | Proposed validation or mitigation |
| --- | --- | --- |
| Cross-origin calls | Host/origin checks; no remote listener | Adversarial origin/host cases, robust schema and request controls |
| Arbitrary shell execution | No shell endpoint; fixed vocabulary | Explicit capability broker, negative tests |
| Malicious or oversized input | Limited body/prompt/read size and selected validation | Full JSON schema, content validation, error sanitization, rate limits |
| Loopback service abuse | IPv4 loopback and checked browser origin | User authentication for sensitive operations, request tokens, local attacker model |
| Model prompt injection | Model output displayed, not executed | Independent policy, red-team invalid plans and unsafe data flow |
| Local data theft | Encrypted note content when locked | Hardened storage, stronger passphrase guidance, backup and threat review |
| Data deletion or tampering | No integrity-protected workspace store | Durable signed audit, verified backups, access control |
| Supply-chain compromise | Minimal dependency footprint | Signed releases, provenance, SBOM, reproducible packaging and update verification |
| Resource exhaustion | Selected bounds and upstream timeout | Concurrent-job limits, admission control, load tests and cancellation |
| Unintended external inference | Direct frontend uses loopback only; backend configuration is trusted | Explicit offline profile, egress policy, provider identity and privacy testing |

The standard-library HTTP server and browser localStorage are not production trust boundaries. An attacker with access to the local account, runtime process, page execution context or Ollama service can bypass or undermine assumptions. The UI confirmation dialog is a user-experience control and not proof of authenticated authorization.

### 11.2 Crypto and knowledge data

The GEN I encrypted notes use Web Crypto AES-GCM and PBKDF2 [R7]. Users must choose a strong, unique passphrase; the current UI's minimum length of eight characters is not a guarantee of adequate entropy. The key derivation iteration count is a prototype parameter rather than a claim of compliance with every contemporary threat model. The future design should assess and document password-derivation cost, migration, authenticated metadata, secure key handling and backups. If browser storage or the passphrase is lost, the prototype does not support recovery. A compromised script or device can access unlocked plaintext. Audit, simulated state and checkpoints are not encrypted by the note vault.

### 11.3 Future cryptographic agility

For authenticated distribution, investigate well-supported transport cryptography and migration patterns. NIST standardized ML-KEM, ML-DSA and SLH-DSA in FIPS 203, 204 and 205 respectively [R8]. These are distinct key-establishment and signature primitives, not general substitutes for encryption. They are candidates for carefully scoped future cryptographic agility studies. GEN I implements none of these post-quantum algorithms. No NEXUS product is currently certified against a cryptographic or security standard.

### 11.4 Governance model

The project should maintain an explicit policy register describing permitted operations, data categories, risk tiers, default denial, approval requirements and retention. Each material action must have a responsible human or service identity, authenticated and authorized separately from a model. A useful audit record would contain timestamp, actor, action, parameters or safe digest, policy decision, approval, execution result and software version. Avoid storing unnecessary private prompts or sensitive data in logs.

Security defect disclosure, controlled vulnerability reproduction, severity assessment and fixes should be managed in a defined process before public production use. The public repository currently has no selected software license; public visibility is not an assertion of an open-source license. Dependencies and model licenses must be reviewed before distribution.

## 12. Reliability and observability

### 12.1 Failure handling

GEN I returns descriptive errors for many unavailable model or malformed-input cases, and local tools remain independently useful in the browser lab. It has no system-service supervisor or automatic host repair. Proposed future services should have bounded retries with jitter, deadlines, rate limiting, bounded queues, dependency isolation and health checks. Idempotent operations may be retried safely within policy; side-effecting actions must be reconciled before retry.

Use a state machine for approved execution: proposed → validated → authorized → scheduled → running → completed, failed or cancelled. Record transitions. If policy or authentication fails, reject the job. If an accelerator fails, retry on an approved fallback only when compatible, idempotent and permitted by the data policy. Do not silently send private work to external services.

### 12.2 Recovery hierarchy

1. **Workspace recovery:** implemented in GEN I for a limited subset of settings.
2. **Application recovery:** future service restart, state schema validation and recoverable storage.
3. **Deployment recovery:** future atomic image upgrades and known-good rollback in laboratory testing; Fedora's documented atomic deployment tooling is an upstream reference [R5].
4. **Operating-system and hardware recovery:** independent platform tools and qualified human procedures.

Never label a workspace restore as complete OS recovery. Ensure upgrades preserve data format compatibility or have documented migration and rollback limitations.

### 12.3 Observability specification

Record measurements with timestamps, units, sampling period, provenance and validity flags. Proposed event metrics include request latency by endpoint, job queue depth, CPU and memory use, model cold-start time, tokens per second, resource-constraint violations, authorized action count, errors by type and recovery time. Preserve real and simulated metrics in disjoint namespaces. Do not fill missing telemetry with invented values. Define retention and redaction policies before collecting telemetry across users or devices.

## 13. Deployment and engineering practices

### 13.1 Run GEN I

On a supported research Linux system, with Python 3.9+:

```bash
git clone https://github.com/nickjaimes/QUENNE-NEXUS-OS-.git
cd QUENNE-NEXUS-OS-
python3 server.py
```

Open http://127.0.0.1:8765 and stop the runtime with Ctrl+C. No root privileges or installation of extra Python packages is required. For MIND, separately install and configure Ollama via its official documentation [R6], run it on loopback, provision a resource-appropriate local model, and verify its execution mode. No download or execution of an arbitrary model or command is performed by NEXUS automatically.

### 13.2 Development and test environment

```bash
python3 -m unittest discover -s tests -v
node --check web/app.js
```

The Node.js command is an optional syntax check. Use a disposable VM where practical for operating-system research. A Mac may host a Linux VM or development environment, but successful execution on every Mac, Linux distribution or hardware architecture has not been established. The current repository provides source code, not an OS disk image.

### 13.3 Future packaging

Consider a reproducible package and a systemd user service after the runtime is hardened. Evaluate rootless isolation and delegated Linux controls in a test environment. For a bootable image research track, use an existing Linux distribution's supported build tools and document base-image provenance, hardware and firmware requirements, installation, image signing, user data migration and recovery. Do not distribute as a general-purpose operating system until those tests pass.

Release policy should require versioned source, changelog, documentation, hashes, tests and known limitations. Generated archives should be built from an identified commit, carry no credentials and avoid bundling models whose license has not been verified.

## 14. Verification and benchmark program

### 14.1 Current evidence

Five automated tests in the repository's test suite have been executed successfully on the development Linux environment during the GEN I upload. The tests use a temporary loopback server and do not require Ollama or physical accelerator hardware.

| Test | Expected result | Recorded GEN I result |
| --- | --- | --- |
| Console GET | HTML contains QUENNE NEXUS OS | PASS |
| Foreign origin GET | HTTP 403 | PASS |
| POST without origin | HTTP 403 | PASS |
| Invalid prompt | HTTP 400 | PASS |
| Telemetry GET | Runtime identifier and CPU/memory fields | PASS |

JavaScript syntax checking also passed. Browser preview confirmed the dashboard rendered and a predefined quantum measurement sampling run displayed counts. Repository files were fetched and verified against the local source after upload. These observations establish basic prototype behavior, not comprehensive correctness, security or load-test coverage.

### 14.2 Proposed next-stage verification matrix

| Test category | Baseline / fixture | Acceptance evidence |
| --- | --- | --- |
| Live local inference | Known locally installed model | Successful bounded response; backend execution mode recorded |
| Chat errors | Missing backend, timeout, invalid model and data | Explicit bounded failure; no unapproved fallback |
| Frontend | Desktop and mobile browsers; keyboard navigation | All module routes and required controls pass functional tests |
| Vault | Known messages, wrong password, tampered ciphertext, storage failure | Valid round-trip; authentication failure and safe error handling |
| Checkpoints | Modified profile/node/rule fixtures | Selected values restore; excluded state remains unaffected |
| Simulations | Analytic reference values and seeded fixtures where needed | Results within defined numerical/statistical limits |
| Security | Malformed JSON, malicious origin, resource exhaustion and prompt injection | Denials and bounded failures; no unapproved actions |
| Scheduling | Default Linux behavior and documented static policies | Compare task completion, overhead, latency, fairness and energy |
| Recovery | Isolated failure injection | Restore declared scope and quantify recovery time |
| Mesh | Authenticated laboratory nodes and network partitions | Correct lease behavior, no duplicate side effects, explicit failures |
| Hardware | Vendor-supported benchmark and inspection tools | Reproducible actual-device results with backend identity |

### 14.3 Benchmark methodology

A scientific evaluation should publish the software commit, kernel/distribution version, processor and accelerator details, memory, driver and firmware versions, model and quantization, workload definitions, input datasets, measurement instruments, network conditions and thermal conditions. Separate model load time from steady-state inference. Run repeated trials with fixed or recorded seeds and report distributions, confidence intervals or variability, not just best results.

Compare work completed, wall-clock time, median and p95 latency, throughput, peak memory, scheduling overhead, energy per completed task, failure rate and workload fairness. Define the experimental and baseline policy in advance; keep workload and environment equivalent. A statistically inconclusive or adverse result should be reported honestly. Do not compare a classical simulation with an unrelated hardware benchmark and call the difference a quantum advantage.

No numerical system-wide improvement target is claimed in this revision. Establish performance and security acceptance thresholds on the intended target platforms before scaling research.

## 15. Development milestones and acceptance gates

| Generation | Research focus | Exit gate |
| --- | --- | --- |
| **GEN I — Foundation** | Browser console, loopback telemetry, local model integration, research labs | Source, docs and smoke tests available; live inference and browser/security regression still pending |
| **GEN II — Intelligence** | Typed policy engine, local model registry, resource control and recovery experiments | Demonstrated least-privilege execution, baseline comparison, validated rollback and audit |
| **GEN III — Hypercore** | Authenticated distributed execution, heterogeneous resources and packaging | Tested identity, isolation, network failure behavior, hardware adapters and reproducible benchmark |
| **GEN IV — Quantum** | General simulation; optional quantum, photonic and neuromorphic device integrations | Verified simulator semantics, backend provenance and independently repeatable measurement |

This is a stage-gated research roadmap, not a forecast or guaranteed delivery timetable.

### 15.1 First engineering priorities

- Validate live Ollama inference and offline-only mode on nominated hardware.
- Add API schema, error, concurrency, timeout and origin tests; assess loopback threat model.
- Add automated browser tests for vault, checkpoints, command routing, simulations and accessibility.
- Produce a documented distribution-package prototype and a reproducible installation check.
- Define typed resource and policy contracts; implement a read-only capability inventory.
- Investigate a narrow user-space execution broker only after threat review and safety tests.
- Establish a reproducible classical workload and energy benchmark before considering specialized hardware.
- Publish test evidence, known issues, versioned documentation and release provenance.

## 16. Limitations, risks and research ethics

| Risk | Research consequence | Response |
| --- | --- | --- |
| Overstated intelligence or self-healing | Users mistake workspace functions for OS capabilities | Explicit simulation/implementation labels and scope limits |
| Model hallucination or prompt injection | Unsafe proposed action or disclosure | Independent policy and human approval, reject invalid output |
| Resource overhead | Intelligence consumes more resources than it saves | Benchmark against simpler conventional approaches |
| Device incompatibility | False capability assumptions or failed execution | Hardware-specific adapters, conservative fallback |
| Data exposure | User notes or prompts leave intended boundary | Consent, explicit backend selection and egress controls |
| Incomplete security | Local prototype treated as a security product | No production deployment before security review |
| Non-repeatable scientific results | Unreliable performance claims | Published environment, fixtures, provenance and uncertainty |
| Licensing ambiguity | Unapproved distribution of third-party components | License inventory and owner-approved licensing plan |

The name "operating system" describes the program's long-term research ambition. GEN I must be represented as a user-space prototype, with an eventual Linux distribution becoming a separate, testable engineering milestone. "Adaptive", "autonomous", "self-healing", and "quantum-ready" are research objectives, not guarantees of current system properties. No claim is made of artificial general intelligence, physical quantum processing, quantum speedup, certified cyber protection, safety-critical control, or independent validation. Any future use in healthcare, transportation, industrial control or other high-consequence environments requires appropriate independent domain review and certification.

## 17. Conclusion

QUENNE NEXUS OS proposes an intelligence architecture that builds upon a mature Linux foundation rather than placing unrestricted autonomy inside the kernel. Its defining research question is whether governed coordination can improve the practical use of diverse computing resources while keeping policy, execution and human authorization separate.

GEN I is an operational first step: a compact local runtime, browser console and transparent simulations backed by an initial suite of automated tests. The value of the next generations will be established by reproducible evidence, robust isolation, safe recovery, realistic hardware integration and measured improvements against conventional baselines.

The guiding principle remains: **computing intelligence should assist and coordinate; trusted mechanisms and accountable humans should govern.**

## 18. References and source traceability

The references below provide technical foundations, not endorsements of NEXUS or evidence that the proposed architecture is implemented. Links were checked during preparation on 24 December 2026. Upstream documentation can change, so future implementation work should pin the applicable release or standard.

- **[R1] Linux Kernel Documentation — Control Group v2.** [Official documentation](https://cdn.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html).
- **[R2] Linux Kernel Documentation — Extensible Scheduler Class (sched_ext).** [Official documentation](https://kernel.org/doc/html/latest/scheduler/sched-ext.html).
- **[R3] Linux Kernel Documentation — Heterogeneous Memory Management.** [Official documentation](https://kernel.org/doc/html/latest/mm/hmm.html).
- **[R4] Linux Kernel Documentation — CXL Devices and Protocols.** [Official documentation](https://www.kernel.org/doc/html/latest/driver-api/cxl/devices/device-types.html).
- **[R5] Fedora Project — Silverblue Cheat Sheet (deployment and rollback reference).** [Official documentation](https://docs.fedoraproject.org/en-US/fedora-silverblue/_attachments/silverblue-cheatsheet.pdf).
- **[R6] Ollama — Quickstart and local inference API usage.** [Official documentation](https://docs.ollama.com/quickstart).
- **[R7] W3C — Web Cryptography API Level 2, working draft dated 16 December 2026 (AES-GCM and PBKDF2 reference).** [Versioned draft](https://www.w3.org/TR/2026/WD-webcrypto-2-20261216/).
- **[R8] NIST CSRC — Approval of Post-Quantum Cryptography FIPS 203, 204 and 205, 13 August 2024.** [Official announcement](https://csrc.nist.gov/News/2024/postquantum-cryptography-fips-approved).

### GEN I repository evidence

The following source blob IDs were retrieved from the project's main branch while preparing this revision:

| File | Git blob SHA |
| --- | --- |
| README.md | 61548286a02fb4a9ffd891c3cc9b5b44d22ba2ca |
| server.py | 3db356083b761405f60efc6bbca1f72c7413a159 |
| web/app.js | 9ccd21cc8c321fe6027f3e6e5554640d7ab474e9 |
| tests/test_runtime.py | de330b887acbf90a68dd18af9368c94557fd250b |
| docs/ARCHITECTURE.md | 7370d0d197878889cc98b368100e1edcab541510 |
| docs/ROADMAP.md | c731204f4644b253121dbe14f7afc24bf0feebb4 |

This technical baseline may evolve. Future versions should update the traceability table and identify new evidence rather than imply features existed in earlier commits.

## 19. Glossary

| Term | Meaning |
| --- | --- |
| AHI | Adaptive Hybrid Intelligence, the NEXUS research concept |
| AES-GCM | Authenticated encryption using AES in Galois/Counter Mode |
| cgroup | Linux control group mechanism for resource management |
| CXL | Compute Express Link |
| eBPF | Extensible Berkeley Packet Filter infrastructure |
| FPGA | Field-programmable gate array |
| HMM | Heterogeneous Memory Management |
| LLM | Large language model |
| NPU | Neural processing unit |
| PBKDF2 | Password-based key derivation function 2 |
| QPU | Quantum processing unit |
| SBOM | Software bill of materials |
| sched_ext | Extensible Linux scheduler class |
| User space | Execution outside the privileged kernel |

---

**QUENNE NEXUS OS | QUENNE Research Institute — Japan**

Technical Whitepaper QRI-NEXUS-WP-001, Revision 1.0 · GEN I Foundation reference baseline.

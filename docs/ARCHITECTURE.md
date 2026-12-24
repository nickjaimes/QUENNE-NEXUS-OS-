# GEN I Engineering Specification

## System boundary
NEXUS is a Linux user-space research console, not a Linux distribution. The Python standard-library HTTP server binds to 127.0.0.1:8765. The frontend is vanilla HTML/CSS/JavaScript; it can also run in a hosted browser sandbox without system access.

## Data and interfaces

| Interface | Method | Behavior |
|---|---|---|
| /api/status | GET | CPU count, platform, architecture, total RAM, load and uptime when available |
| /api/models | GET | Model names discovered from the loopback Ollama service |
| /api/chat | POST | Validated model and prompt, forwarded to local Ollama, capped output |
| / | GET | Static console |

The runtime validates the host and origin; POST requires a same-origin request with JSON. Requests are limited to 64 KiB, prompts to 16,000 characters, and model responses to an 8 MB read. The server forwards only to Ollama at 127.0.0.1:11434; it does not accept user-specified remote endpoints. No shell command execution is exposed. The browser uses application-level approvals for sensitive workspace changes. These protections are baseline safeguards, not an audited production security architecture.

## Storage
The browser persists research settings, audit records, checkpoints, virtual node inventory, sensor rules, encrypted vault entries and a salt in localStorage. The vault uses PBKDF2-SHA256 (250,000 iterations) and AES-GCM with random 96-bit IVs. The decryption key is retained only in memory during unlocking. Browser localStorage is not tamper-resistant; an application or device compromise can affect trust. No sync or external backup is implemented.

## Hybrid computing model
GEN I calculates illustrative device placement policies, allocates simulated jobs to virtual slots, samples predefined two-qubit measurement probabilities, calculates optical link power, estimates energy use, and evaluates user-defined sensor thresholds. These are not host-level control algorithms or measured hardware benchmarks.

## Planned production architecture
A future privileged broker must be narrowly scoped, separately authenticated and audited. AI decisions must be policy checked; user approval is necessary for sensitive operations, with reversible actions where practical. Actual accelerator support requires hardware-specific drivers and benchmarks. Quantum and photonic backends must be explicitly distinguished from simulation.

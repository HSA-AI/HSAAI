# Changelog

All notable changes to **HSAAI — Hybrid Sovereign Agentic AI**
will be documented in this file.

HSAAI is an independent, private, hybrid, sovereign,
self-hosted Enterprise AI Platform founded, architected,
and engineered by **Haithim Nasher (هيثم ناشر)**.

**Founder, Principal AI Platform Engineer & Lead Architect**

The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the maintained release series follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Historical version identifiers from earlier development
baselines are preserved separately for traceability.

## [Unreleased]

### HSAAI Project Identity & Documentation Update — 2026-12-14

### Changed

- Adopted the new project identity:
  **HSAAI — Hybrid Sovereign Agentic AI**.
- Defined HSAAI as an independent Enterprise AI Platform.
- Standardized project branding across English and Arabic
  technical documentation.
- Updated project leadership and original authorship information.
- Aligned the project identity with Hybrid AI, Sovereign AI,
  Agentic AI, Private AI, and Self-Hosted Enterprise AI.
- Prepared updated project documentation for:
  `README.md`, `START_HERE_AR.md`, `QUICKSTART.md`,
  `AUTHORS.md`, `LICENSE`, and `CHANGELOG.md`.
- Removed obsolete organization-specific references
  from the updated documentation.
- Improved Enterprise AI, Enterprise RAG, local LLM,
  Agentic AI, AI governance, LLMOps, MLOps,
  DevSecOps, and Kubernetes discoverability.
- Preserved historical engineering evidence, release records,
  technical architecture, and validation results.
- Distinguished experimental intelligence modules from
  production-validated platform capabilities.
- Distinguished controlled AI benchmark results from
  universal AI performance claims.
- Separated Kubernetes CI acceptance from external
  production Kubernetes acceptance.

### Documentation

- Updated the project description to reflect private,
  hybrid, sovereign, and self-hosted Enterprise AI.
- Standardized the project acronym:

  - H — Hybrid
  - S — Sovereign
  - A — Agentic
  - AI — Artificial Intelligence

- Updated English and Arabic project descriptions.
- Improved engineering documentation and project attribution.
- Preserved official repository and release references.
- Documented external production acceptance boundaries.

### Licensing

- Proposed **HSAAI Enterprise Proprietary Software
  License Version 1.2 — December 2026**.
- Preserved original project authorship and applicable
  intellectual-property rights.
- Clarified independent project ownership.
- Preserved third-party licensing obligations.
- Clarified enterprise licensing, commercial deployment,
  evaluation, and future intellectual-property transfer
  requirements.

### Project Leadership

- Original Founder: Haithim Nasher.
- Original Architect: Haithim Nasher.
- Principal AI Platform Engineer: Haithim Nasher.
- Lead Architect: Haithim Nasher.
- Official Repository: https://github.com/HSA-AI/HSAAI
- Founder Profile: https://github.com/HaithimNasher

### Release Status

- Documented published release: `v4.1.0`.
- External production Kubernetes acceptance remains pending.
- Documentation and identity changes do not independently
  constitute a new software release or establish new
  runtime validation results.

---

## [4.1.0] — 2026-10-22 — Enterprise RAG Local Runtime

### Summary

Enterprise AI release focused on the authenticated
local LLM runtime, Enterprise RAG validation,
grounded AI answers, retrieval security,
citation quality, container image supply-chain
validation, and Kubernetes-oriented deployment.

### Release Information

- Release: HSAAI v4.1.0 — Enterprise RAG Local Runtime.
- Release tag: `v4.1.0`.
- Release date: 2026-10-22.
- Release commit:
  `23c45bb066497d31bbd135bafddc0e3ef5194a91`.
- Pull Request: PR #29.
- Pull Request validation: **45/45 successful checks**.
- Main Branch validation: **6/6 successful workflows**.
- Release status: Published.

[View HSAAI v4.1.0 Release](https://github.com/HSA-AI/HSAAI/releases/tag/v4.1.0)

### Validated — Enterprise AI Runtime

- Authenticated local LLM inference using Ollama.
- Local model: `qwen2.5:7b-instruct`.
- Enterprise RAG Document End-to-End validation.
- Enterprise document retrieval.
- Grounded answer generation.
- Citation validation.
- Retrieval security evaluation.
- Cross-encoder relevance evaluation.
- Authenticated Live LLM Answer Quality.
- Overall AI Quality Gate.

### Verified — Enterprise AI Quality

| Capability | Validated Result |
|------------|------------------|
| Live Local LLM | PASS |
| Local LLM Runtime | Ollama |
| Validated Model | qwen2.5:7b-instruct |
| Enterprise RAG End-to-End | PASS |
| Retrieval Precision | 100% |
| Retrieval Recall | 100% |
| Citation Precision | 100% |
| Citation Recall | 100% |
| Prompt Injection Accuracy | 100% |
| LLM Grounded Rate | 100% |
| Required Fact Recall | 86.61% |
| Retrieval Security Gate | PASS |
| Publishable Answer Quality | PASS |
| Overall AI Quality Gate | PASS |
| Benchmark Errors | 0 |

Benchmark percentages describe the documented,
controlled HSAAI evaluation suite.

These results do not constitute claims of universal
AI accuracy, unrestricted security, or guaranteed
performance across all deployment environments.

### Verified — Release Engineering

- Continuous Integration — PASS.
- Docker Build Validation — PASS.
- Production Image Supply Chain — PASS.
- RAG Document End-to-End — PASS.
- Authenticated Live LLM Answer Quality — PASS.
- Kubernetes CI Acceptance — PASS.
- Main Branch workflows — 6/6 successful.
- Pull Request checks — 45/45 successful.

The successful release workflows validate the documented
release commit in the repository CI environment.

They do not independently establish acceptance on an
external production Kubernetes cluster.

### Kubernetes Runtime Acceptance — Related CI Evidence

| Verification | Result |
|--------------|--------|
| Kubernetes Runtime Acceptance | PASS |
| Runtime Environment | Kind CI |
| Kubernetes Version | v1.32.2 |
| Kubernetes Nodes | 1/1 Ready |
| Helm Runtime Deployment | PASS |
| Application Deployments | 12/12 Available |
| Application Pods | 12/12 Ready |
| Data Plane Pods | 6/6 Ready |
| Total Pods | 18/18 Ready |
| Container Restarts | 0 |
| Internal Service Readiness | PASS |
| Tested Container Image Tag | sha-33ff3f81702c |
| GitHub Actions Run | 39791353596 |
| Test Date | 2026-10-22 |
| External Kubernetes Acceptance | PENDING |
| v4.1.0 Image-Specific Runtime Acceptance | Not established by this run |

Engineering evidence:

https://github.com/HSA-AI/HSAAI/actions/runs/39791353596

The documented runtime test deployed HSAAI to an
ephemeral Kind Kubernetes cluster inside GitHub Actions.

All 12 application deployments became Available,
all 18 application and data-plane Pods were Ready,
and the recorded container restart count was zero.

Transient startup readiness warnings were observed
for some components. Subsequent readiness checks passed.

The tested container images used tag:

`sha-33ff3f81702c`

This evidence must not be represented as runtime
acceptance of the v4.1.0 release images themselves
or as external production Kubernetes acceptance.

### Validated AI Execution Architecture

Keycloak / JWT
→ Security Controls
→ Enterprise RAG
→ Qdrant
→ Cross-Encoder Relevance Gate
→ LLM Gateway
→ Ollama
→ qwen2.5:7b-instruct
→ Grounded Answer
→ Citation Validation.

### Pending — External Production Acceptance

- Deployment on a real external Kubernetes cluster.
- Runtime acceptance of the selected release images.
- Production authentication and authorization validation.
- Production secrets and secrets rotation.
- Persistent storage and PVC validation.
- TLS and network security controls.
- Backup and restore validation.
- Disaster recovery acceptance.
- Enterprise security and compliance approval.
- Final operational acceptance.

### Release Classification

**Validated Enterprise AI Release —
External Production Acceptance Pending.**

---

## [4.0.0] — Production Release

### Summary

Documented Enterprise AI production-oriented release
focused on backend engineering, security validation,
dependency auditing, authenticated end-to-end testing,
production runtime parity, Kubernetes CI acceptance,
release integrity, and packaging quality.

### Verified — Release Quality

| Area | Historical Result |
|------|-------------------|
| Release | HSAAI v4.0.0 |
| Release Commit | 80b7806 |
| Final Release Validation | 32/32 successful |
| Backend Coverage | 80.43% |
| Required Coverage | ≥80% |
| Security Validation | PASS |
| Dependency Audits | PASS |
| Authenticated Enterprise E2E | PASS |
| Production Runtime Parity | PASS |
| Kubernetes CI Acceptance | PASS |
| Release Package Hygiene | PASS |
| Artifact Integrity | SHA-256 recorded |

### Release Artifact

`HSAAI_v4.0.0.zip`

### Historical SHA-256

`4e8e69695537adccbc969c4f7a3047ffd844cc46439d3cc86d055da9b6e9c2d2`

[View HSAAI v4.0.0 Release](https://github.com/HSA-AI/HSAAI/releases/tag/v4.0.0)

The release publication date is not established
by the supplied release record.

The documented coverage result applies to the historical
v4.0.0 release and must not be represented as a new
coverage measurement for v4.1.0.

External production acceptance remains subject
to the target deployment environment.

---

## [4.0.0-rc.2] — 2026-09-27 — Documented Source Snapshot

### HSAAI v4 Documentation & Production Hardening

### Changed

- Source version aligned to `4.0.0-rc.2`.
- Backend coverage reached **80.43%**, passing
  the enforced ≥80% quality gate.
- GitHub quality-gate result reached **6/6 successful**.
- Docker Build Validation, dependency audits,
  Continuous Integration, and Security Validation
  were passing.
- Repository documentation refreshed for Enterprise AI,
  Enterprise RAG, Agentic AI, AI agents,
  multi-agent systems, knowledge graphs, AI governance,
  LLMOps, MLOps, DevSecOps, and Kubernetes discoverability.
- Validation evidence separated from historical snapshots.
- Production classification at the time remained
  **Production Candidate** pending real deployment acceptance.

### Verified — Backend Coverage

| Metric | Result |
|--------|--------|
| Source Version | 4.0.0-rc.2 |
| Python Statements | 17,302 |
| Covered Statements | 13,916 |
| Missing Statements | 3,386 |
| Python Coverage | 80.43% |
| Required Coverage | ≥80% |
| Coverage Gate | PASS |
| GitHub Quality Gates | 6/6 successful |

The required backend coverage threshold was achieved
without lowering the enforced 80% threshold or
excluding production modules solely to increase coverage.

### Historical Acceptance Status

- Continuous Integration — PASS.
- Docker Build Validation — PASS.
- Backend Coverage — PASS.
- Security Validation — PASS.
- Dependency Audits — PASS.
- Kubernetes Acceptance — pending at snapshot date.
- Full Runtime Acceptance — pending at snapshot date.
- Final Production Approval — not granted at snapshot date.

This section records the documented state of the
project on 27 September 2026.

---

## [3.0.0] — 2026-08-28 — Production Tooling Release

### Fixed

- **Gateway orphan-token defect (V3 audit)** —
  `hsaai-ctl` started `desktop_gateway.py` without
  `DESKTOP_API_TOKEN`, so the gateway generated a
  random token no client could ever know
  (permanent 401s). The token is now pinned from
  `runtime/desktop-gateway-token.txt`
  (auto-generated on first start, `chmod 600`).

- **Hardcoded machine paths** —
  `hsaai-env.sh` and `setup-runtime.sh` carried
  absolute sandbox paths. Both now self-locate the
  project root and derive `RUNTIME/DATA/LOGS`
  (overridable via `HSAAI_RUNTIME` /
  `HSAAI_DATA_DIR` / `HSAAI_LOG_DIR`), so the
  package deploys on any compatible Linux account layout.

- **Desktop input test focus race** —
  first keystroke after the VNC click was swallowed
  by xterm focus settling; test now settles focus
  first (PASS re-verified).

### Added — Production Tooling

All under `deployment/native/` unless noted.

- **Secrets externalization** —
  `generate-secrets.sh` writes machine-local
  `.env.native` (chmod 600, values never printed,
  gateway token kept in sync); `hsaai-ctl` sources
  it when present and falls back to development
  defaults otherwise (`HSAAI_DB_PASSWORD`,
  `HSAAI_CLIENT_SECRET`, `HSAAI_APP_ENV`).

- **`preflight-check.sh`** —
  production preflight: rootfs binaries,
  runtimes (backend venv / web build),
  port availability, disk headroom,
  data-directory writability,
  secret-file permissions, `.gitignore` guard.

- **`backup-native.sh` / `restore-native.sh`** —
  consistent online backups:
  PostgreSQL `pg_dump -Fc` (MVCC),
  Redis `BGSAVE` + RDB copy,
  Qdrant snapshot API
  (create → download → cleanup),
  manifest file, 14-copy retention.

- **Systemd units for production hosts** —
  `deployment/production/install-systemd-units.sh`
  generates 7 hardened units
  (NoNewPrivileges/ProtectSystem=strict/
  PrivateTmp/PrivateDevices),
  dedicated environment file
  `/etc/hsaai/hsaai.env` mode 600,
  and automatic restart.

- **`PRODUCTION_RUNBOOK_AR.md`** —
  Arabic operations runbook:
  installation, secrets rotation, daily operations,
  backup/restore, upgrade/rollback, security checklist,
  troubleshooting matrix, and acceptance criteria.

- **`env.native.example`** —
  safe placeholder-only environment template.

### Verified — Live Runtime

- 8/8 services UP after full restart.
- `/ready` = ready
  (PostgreSQL ok + Qdrant ok).
- 59 database tables.
- `/login` returned HTTP 200.
- OIDC JWKS (RSA) served.
- Redis PONG.
- Desktop Gateway full lifecycle:
  create → status → live snapshot.png →
  delete → 404.
- Wrong token → 401.
- Real remote-desktop input chain PASS
  (vncdotool → x11vnc → Xvfb → xterm →
  file on disk).
- FFmpeg `x11grab` screenshot shows a genuine
  X11 desktop (xterm + xclock).

These results describe the historical tested runtime.

---

## [2.0.0] — 2026-08-28

### Fixed — Enterprise SSO Flow

All reported as verified end-to-end at runtime.

- **C-06** Broken OIDC sign-in:
  server-side Route Handler invoked a client-side
  function — replaced with a server client,
  so `login → IdP → PKCE → callback`
  completes and `/v1/auth/me` resolves.

- **C-07** Token-exchange `redirect_uri` mismatch:
  URI is now derived from forwarding headers
  instead of a hardcoded origin.

- **C-08** Session cookie `Secure` flag made
  configurable (`HSAAI_COOKIE_SECURE`)
  so local/HTTP deployments can authenticate.

- **C-09** Post-callback redirect origin derived
  from request headers (was `0.0.0.0`).

### Added

- **Demo Identity Provider** —
  `deployment/native/mock-keycloak.js`:
  local OIDC/PKCE provider
  (JWKS, authorization code flow, password grant,
  enterprise login page) standing in for Keycloak,
  which required Docker in the historical
  development environment.

  Demo users: `demo.admin` / `demo.user`.

  Demonstration identity providers are restricted
  to local or isolated testing environments.

- **Portable `hsaai-ctl` v2** —
  self-locating paths; works both from the
  packaged tree (`deployment/native/`)
  and a live sandbox (`scripts/`).

- **Arabic product demo video** —
  full 6-minute Arabic master
  (3840×2160 from a 1920×1080 master)
  + 75–90 second executive cut,
  real screen recordings of the running platform,
  Arabic narration, and burned-in Arabic subtitles
  (SRT included).

- `RELEASE_NOTES_v2.md` —
  complete v2 deliverable documentation.

### Changed

- VERSION: 0.6.1 → 2.0.0.
- First full-platform verified release
  in this development series:
  SSO → dashboard → chat → knowledge →
  agents → remote desktop → RBAC → audit,
  all exercised live in the documented environment.

---

## [0.6.1] — 2026-08-28

### Fixed — Post-Deployment Audit

All reported as verified at runtime.

- **C-01** IndentationError in
  `packages/common/imagination`
  (module never loaded).

- **C-02** `alembic==1.14.0` added to
  `services/backend_core/requirements.txt`
  (startup ran `alembic upgrade head`
  without declaring the dependency).

- **C-03** Invalid foreign key
  `department_agent_runs.agent_key → department_agents.key`:
  `key` made UNIQUE in models, migration 0001,
  plus idempotent `0005_dagent_key_unique.py` —
  fresh PostgreSQL deployments no longer fail.

- **C-04** Hardcoded `/data` paths
  (audit logs, RAG uploads/events, encryption salt)
  now fall back to `HSAAI_HOME/data`
  outside Docker instead of crashing at import time.

- **C-05** `/ready` HTTP 500:
  `qdrant_health()` awaited
  (async-in-sync bug).

- **H-01** Browser authentication fallback port
  aligned to API (`:8000`, was Keycloak `:8080`).

- **H-02** Duplicate `redis` pin removed
  from backend requirements.

### Added

- `deployment/native/` —
  verified Dockerless deployment path
  (PostgreSQL 17 + Redis 8 + Qdrant 1.19
  + backend + Next.js standalone
  + remote desktop:
  Xvfb / openbox / x11vnc / noVNC / FFmpeg).

- `hsaai-ctl` service manager.

- Desktop Session REST API (Phase 6).

- End-to-end desktop input test (PASS).

- `FIXES_v0.6.1.md` —
  full audit report of this release.

---

## [0.6.0] — 2026-08-03

### Added — Experimental Intelligence and Knowledge Modules

#### 7 New Packages

- `precognition` (279 LoC) —
  experimental future-event forecasting
  using weak signals and historical patterns.

- `immune_system` (229 LoC) —
  experimental information-quality defense
  and anomaly-response mechanisms.

- `knowledge_genome` (128 LoC) —
  enterprise knowledge structure mapping,
  lineage, and transformation tracking.

- `collective_intelligence` (117 LoC) —
  human-AI collaborative intelligence mechanisms.

- `temporal_intelligence` (100 LoC) —
  temporal knowledge representation and
  historical-context analysis.

- `semantic_gravity` (166 LoC) —
  semantic knowledge association and clustering.

- `singularity` (160 LoC) —
  experimental multi-layer intelligence
  coordination and convergence detection.

#### 5 New Services

- `precognition_engine` (port 8087) —
  experimental future-event forecasting.

- `immune_system` (port 8088) —
  information anomaly detection and defense.

- `collective_intelligence_engine` (port 8089) —
  human-AI collaboration mechanisms.

- `singularity_engine` (port 8095) —
  multi-layer convergence detection.

- `knowledge_genome_engine` (port 8096) —
  knowledge structure and lineage mapping.

### Changed

- VERSION: 0.5.0 → 0.6.0.
- Total services: 28 → 33.
- Total packages: 52 → 59.

The names of these experimental modules do not
constitute claims of artificial general intelligence,
artificial superintelligence, or scientifically
demonstrated machine consciousness.

---

## [0.5.0] — 2026-08-03

### Added — Reflective and Cognitive-Inspired Intelligence

#### 7 New Packages

- `reflection` (217 LoC) —
  reflective reasoning, bias detection,
  evaluation, and self-correction mechanisms.

- `imagination` (193 LoC) —
  strategic scenario generation using
  five creative techniques.

- `intuition` (158 LoC) —
  heuristic pattern recognition and
  experimental decision-support mechanisms.

- `narrative` (59 LoC) —
  enterprise narrative construction
  and contextual interpretation.

- `quantum_decision` (96 LoC) —
  alternative decision-path exploration.
  The module name does not imply execution
  on quantum-computing hardware.

- `semantic_crystallization` (98 LoC) —
  semantic knowledge consolidation
  and representation.

- `cultural_intelligence` (123 LoC) —
  organizational culture analysis
  and contextual adaptation.

#### 5 New Services

- `reflection_engine` (port 8082) —
  reflection sessions and bias detection.

- `imagination_engine` (port 8083) —
  strategic scenario generation
  and creative insights.

- `intuition_engine` (port 8084) —
  heuristic pattern analysis
  and experimental adaptation.

- `narrative_engine` (port 8085) —
  enterprise narrative construction.

- `quantum_decision_engine` (port 8086) —
  alternative decision-path exploration.

### Changed

- VERSION: 0.4.0 → 0.5.0.
- Total services: 23 → 28.
- Total packages: 45 → 52.

---

## [0.4.0] — 2026-08-03

### Added — Experimental Intelligence Layers

#### 7 New Packages

- `dream_engine` (251 LoC) —
  background memory consolidation and
  pattern discovery during quiet periods.

- `neural_symbolic` (227 LoC) —
  neural-symbolic synthesis for deriving
  auditable rules from learned patterns.

- `time_travel` (148 LoC) —
  counterfactual historical replay and
  alternative decision analysis.

- `emergent` (177 LoC) —
  experimental capability-discovery
  and adaptation mechanisms.

- `empathy` (197 LoC) —
  organizational sentiment and
  engagement-signal analysis.

- `genealogy` (160 LoC) —
  lineage tracking of enterprise
  knowledge artifacts.

- `self_modifying` (158 LoC) —
  experimental architecture-change
  proposal mechanisms.

#### 4 New Services

- `dream_engine` (port 8077) —
  background consolidation cycles.

- `empathy_engine` (port 8078) —
  organizational sentiment analysis.

- `time_travel` (port 8079) —
  counterfactual historical replay.

- `genealogy_service` (port 8081) —
  enterprise knowledge lineage tracking.

### Changed

- VERSION: 0.3.0 → 0.4.0.
- Total services: 19 → 23.
- Total packages: 38 → 45.

Experimental architecture-change mechanisms
must not be interpreted as authorization for
uncontrolled production self-modification.

---

## [0.3.0] — 2026-08-03

### Added — Multi-Agent Coordination, Economy,
### Evolution and Federation

#### 3 New Packages

- `cdc_adapters` —
  SAP/Salesforce/IoT CDC integration with
  enterprise event ingestion
  (247 LoC).

- `a2a_protocol` —
  Agent-to-Agent communication bus
  (141 LoC).

- `federation` —
  cross-organization intelligence
  integration with trust tiers
  (115 LoC).

#### 3 New Services

- `wisdom_marketplace` (port 8074) —
  structured knowledge-artifact exchange
  between authorized organizations.

- `evolution_engine` (port 8075) —
  experimental autonomous
  self-improvement feedback loops.

- `federation_hub` (port 8076) —
  cross-organization intelligence sharing.

#### Agent Civilization Activation

- `multi_agents/main.py` upgraded to use
  Agent Civilization by default.
- 12 agents + Chief Intelligence Supervisor
  + A2A Protocol.
- Constitutional policy enforcement
  on agent actions.
- Wisdom lookup + Failure Memory
  before agent decisions.
- New endpoints:
  - `civilization/agents`
  - `a2a/messages`
  - `failure/record`
  - `wisdom/list`

### Changed

- VERSION: 0.2.0 → 0.3.0.
- Total services: 16 → 19.
- Total packages: 35 → 38.
- multi_agents version: 0.2.0 → 0.3.0.

Cross-organization intelligence sharing remains
subject to authorization, data-sovereignty policies,
confidentiality obligations, and security controls.

---

## [0.2.0] — 2026-08-03

### Added — Advanced Intelligence Layers

#### 8 New Packages

- `causal_intelligence` —
  causal inference and counterfactual
  decision-support mechanisms
  (why / what will / what should / counterfactual).

- `wisdom` —
  knowledge consolidation and
  Failure Memory (T7 + T8).

- `constitution` —
  AI policy constitution with inline
  enforcement (6 chapters).

- `reasoning` —
  six-mode hybrid reasoning with
  mandatory verification.

- `consciousness` —
  enterprise event stream and
  salience-scoring mechanisms.

- `proactive` —
  proactive anomaly, opportunity,
  and risk detection.

- `twin` —
  Digital Twin with Monte Carlo simulation.

- `intelligence_economy` —
  intelligence value measurement
  across six dimensions.

#### 4 New Services

- `consciousness_stream` (port 8070) —
  real-time event ingestion.

- `proactive_intelligence` (port 8071) —
  proactive alerting.

- `digital_twin` (port 8072) —
  scenario simulation.

- `intelligence_economy` (port 8073) —
  intelligence value measurement.

#### Agent Civilization

- 12 enterprise agents with identity,
  purpose, skills, and defined authority.
- Chief Intelligence Supervisor for
  task decomposition and conflict resolution.
- A2A protocol support.

### Changed

- VERSION: 0.1.0 → 0.2.0.
- Total services: 12 → 16.
- Total packages: 27 → 35.

---

## [0.1.0] — 2026-08-03

### Summary

Major upgrade applying 20+ critical fixes (P0)
from the historical v5.0/v5.1 audit reports.

This release addresses security vulnerabilities,
broken services, performance bottlenecks,
and missing compliance-framework identifiers
identified during comprehensive code-level analysis.

### Fixed — P0 Critical (Security & Functionality)

#### workflow_engine — Workflow Execution

- **FIX**: `def run` (sync) called
  `async def` executors (rag/llm/agent)
  without `await` — returned coroutine objects
  that were never scheduled.

  Workflows never actually executed.

  Now `async def run` with proper `await`
  via `asyncio.iscoroutinefunction()` check.

- **FIX**: Added missing `tool` step executor —
  was silently skipped.

  Now calls
  `packages.common.tool_registry.dispatch_tool`.

#### governance — Authorization Bypass

- **FIX**: `/v1/access/check` previously trusted
  client-supplied authorization attributes.

  Authorization attributes including
  `subject.role`, `subject.tenant_id`,
  and `subject.user_id` are now sourced
  from verified JWT claims.

#### Cypher Injection — 2 Locations

- **FIX**: `neo4j_repository.py:152` —
  `rel_type` previously interpolated directly
  into Cypher queries.

  Now validated against a whitelist of
  25 allowed relationship types and an
  alphanumeric format check.

- **FIX**:
  `packages/common/ai/advanced_rag.py:230` —
  tenant and entity query inputs now use
  parameterized Cypher with `$tenant`
  and `$names` parameters.

#### auth_service — Authentication

- **FIX**: In-memory PKCE state —
  lost on pod restart and incompatible
  with multi-replica deployments.

  Now Redis-backed with TTL
  (fallback to in-memory for development).

- **FIX**: In-memory MFA secrets —
  lost on pod restart.
  Now Redis-backed.

- **FIX**: MFA OTP was required but not
  independently verified in this service.

  Now verifies locally via
  `pyotp.TOTP(secret).verify(otp)`.

#### rag_engine — Streaming and Ingestion

- **FIX**: `/v1/answer/stream` awaited
  full `answer()` execution before
  re-emitting response content.

  Time-to-first-token previously depended
  on complete generation latency.

  Now streams tokens directly from
  `llm_gateway /v1/stream` SSE endpoint.

- **FIX**: Serial per-chunk embedding
  during ingestion:
  `[embed_text(c.text) for c in chunks]`.

  Now uses `embed_texts()`
  for batched encoding.

- **FIX**: English-oriented cross-encoder
  `cross-encoder/ms-marco-MiniLM-L-6-v2`
  produced inadequate Arabic relevance scores
  in historical evaluations.

  Now uses multilingual
  `BAAI/bge-reranker-v2-m3`.

- **FIX**: Qdrant `client.search()`
  deprecated in 1.10+.

  Now uses `client.query_points()`
  with fallback for older clients.

#### llm_gateway — Chat Template

- **FIX**: Raw prompt concatenation through
  `/api/generate` caused chat-template
  and message-role handling problems.

  Now uses `/api/chat`
  with a structured `messages` array.

- **FIX**: Token estimation previously used
  a character-count heuristic.

  Now uses `tiktoken` with
  `cl100k_base` encoding
  (fallback to heuristic).

  Token estimation accuracy remains
  dependent on model-tokenizer compatibility.

#### multi_agents — Reflection Layer

- **FIX**: `/v1/run` called `agent.run()`
  directly and did not execute
  `supervisor.run_with_self_correction()`.

  Reflection and self-correction
  execution path activated.

- **FIX**: `preferred_agent` field from MCP
  server was silently dropped
  (not declared in RunRequest).

  Now honored when valid.

#### approvals — Event Loop and SLA

- **FIX**: `notify_approval` used synchronous
  `smtplib.SMTP` and `httpx.post`
  inside asynchronous `create_approval`.

  This blocked the event loop
  for up to 30 seconds per approval.

  Now uses:

  - `aiosmtplib`
  - `httpx.AsyncClient`
  - `asyncio.gather`

  for asynchronous parallel notifications.

- **FIX**: SLA breach detection incorrectly
  selected only two-person approval states.

  Now includes all applicable pending states,
  including `STATE_PENDING`.

#### packages/common — Critical Library Bugs

- **FIX**: `siem_sink.py` —
  `_send_to_siem` called asynchronous
  `_send_to_splunk` without `await`.

  Now properly awaits asynchronous
  SIEM backends.

- **FIX**: `resilience/bulkhead.py` —
  used `threading.Semaphore`
  in asynchronous context
  and incorrectly released a semaphore
  that was never acquired.

  Now uses `asyncio.Semaphore`
  and releases only acquired semaphores.

- **FIX**: `security/vault_client.py` —
  `get_secret_value_sync` had broken
  event-loop handling.

  Now uses a background thread and loop
  for asynchronous context,
  and `asyncio.run()` for synchronous context.

- **FIX**: `abac/__init__.py` —
  authorization previously failed OPEN
  for read operations during OPA outages.

  Now fails CLOSED for all actions
  unless `ABAC_FAIL_OPEN=true`
  (development only).

- **FIX**: `security/audit.py` —
  empty `AUDIT_HMAC_KEY` previously
  disabled integrity verification.

  Now refuses to start in production
  when the required key is unset.

### Fixed — P1 High

#### Enterprise Integrations

- **FIX**: `OutlookConnector.send_mail`
  used `/users/me/sendMail`, which was
  incompatible with the configured
  application-only client credentials flow.

  Now uses:

  `/users/{sender_UPN}/sendMail`

  with `OUTLOOK_SENDER_UPN`
  environment configuration.

#### Compliance

- **FIX**: Restored `NDMO` to the
  `ComplianceFramework` enum.

  The identifier had been removed when
  the historical `compliance_reports`
  service was deleted.

- **ADDED**: `SOX` and `ISO_27001`
  to the `ComplianceFramework` enum.

Framework identifiers represent software
configuration and compliance-oriented capabilities.

Their presence does not independently establish
legal compliance, regulatory approval,
or formal certification.

### Infrastructure Fixes

- **FIX**: `docker-compose.yml` —
  Prometheus alert rules were referenced
  in `prometheus.yml` but never mounted.

  Now mounts:

  `./infrastructure/monitoring/rules:/etc/prometheus/rules:ro`

### Changed

- VERSION: 4.0.0 → 0.1.0
  (development-series reset from the
  earlier analysis-driven version baseline).

- Default cross-encoder:
  `cross-encoder/ms-marco-MiniLM-L-6-v2`
  → `BAAI/bge-reranker-v2-m3`.

- Default LLM endpoint:
  `/api/generate` → `/api/chat` (Ollama).

- ABAC default behavior:
  fail-open for reads → fail-closed
  for all actions
  (unless `ABAC_FAIL_OPEN=true`
  in development).

- AUDIT_HMAC_KEY:
  optional → required in production.

### Migration Notes

1. **Set `AUDIT_HMAC_KEY`** environment variable
   in production (required now).

2. **Set `OUTLOOK_SENDER_UPN`** environment
   variable for Outlook integration.

3. **Install `tiktoken`** for token estimation:

   `pip install tiktoken`

4. **Install `aiosmtplib`** for asynchronous email:

   `pip install aiosmtplib`

5. **Install `redis`** for PKCE/MFA persistence:

   `pip install redis`

6. **Set `ABAC_FAIL_OPEN=false`**
   (default) in production.

   Fail-open behavior must remain restricted
   to controlled development environments.

7. **Download `BAAI/bge-reranker-v2-m3`**
   multilingual reranking model.

8. **Redeploy all affected services** —
   fixes touch 12+ files across 8 services.

---

## Historical Development Baseline

The following version identifiers belong to earlier
development and audit records.

Some identifiers were reused in the later
maintained release series.

These records are retained for historical
traceability and must not be interpreted
as duplicate published release tags.

### Historical [4.0.0] — 2026-07-04

Earlier development baseline covering
enterprise connectors, Vault integration,
SIEM integration, and WAF-oriented security.

Detailed historical changes remain subject
to the available original engineering records.

### Historical Version History Summary

| Version | Date | Score | Notes |
|---------|------|-------|-------|
| 1.0.0 | 2026-01-15 | 61/100 | Initial development baseline |
| 2.0.0 | 2026-06-24 | 73/100 | PKCE, MFA, ABAC, PII |
| 3.0.0 | 2026-06-24 | 86/100 | Patroni, Qdrant cluster, MCP |
| 4.0.0 | 2026-07-04 | 94/100 (claimed) | Connectors, Vault, SIEM, WAF |
| 5.0 | 2026-07 | 7.6/10 | Service cleanup, port fixes |
| 5.1 | 2026-07 | 9.8/10 (claimed) | Code quality, mTLS default |
| 0.1.0 | 2026-08-03 | 8.5/10 (target) | 20+ P0 fixes from audit |

Historical scores are retained as recorded.

Claimed scores and target scores are not
independently verified benchmark results
and must not be treated as comparable
production-quality measurements.

---

## Maintained Version History Summary

| Version | Date | Description |
|---------|------|-------------|
| Unreleased | 2026-12-14 | Proposed independent identity and documentation update |
| 4.1.0 | 2026-10-22 | Enterprise RAG Local Runtime |
| 4.0.0 | Not established | Documented Production Release |
| 4.0.0-rc.2 | 2026-09-27 | Production Candidate source snapshot |
| 3.0.0 | 2026-08-28 | Production Tooling Release |
| 2.0.0 | 2026-08-28 | Enterprise SSO and Platform Runtime |
| 0.6.1 | 2026-08-28 | Post-Deployment Audit |
| 0.6.0 | 2026-08-03 | Experimental Intelligence Modules |
| 0.5.0 | 2026-08-03 | Reflective and Cognitive-Inspired Intelligence |
| 0.4.0 | 2026-08-03 | Experimental Intelligence Layers |
| 0.3.0 | 2026-08-03 | Multi-Agent Coordination and Federation |
| 0.2.0 | 2026-08-03 | Advanced Intelligence Layers |
| 0.1.0 | 2026-08-03 | Critical Engineering and Security Fixes |

---

## Engineering Validation Policy

HSAAI distinguishes between:

- Source code implementation.
- Experimental capabilities.
- Automated unit testing.
- Backend coverage validation.
- Integration testing.
- Authenticated end-to-end testing.
- Controlled AI benchmark evaluation.
- Local LLM runtime validation.
- Docker image validation.
- Container image supply-chain validation.
- Kubernetes CI runtime acceptance.
- Release-image-specific runtime acceptance.
- External enterprise deployment acceptance.
- Final production operational approval.

A successful result in one validation category
does not independently establish successful
acceptance in every other category.

Historical validation results apply only
to their documented configurations,
software versions, test datasets,
and execution environments.

---

## Project Identity

**HSAAI — Hybrid Sovereign Agentic AI**

**Private, Sovereign, Self-Hosted Enterprise AI Platform**

HSAAI is an independent, modular Enterprise AI Platform
designed for secure generative AI, Enterprise RAG,
local LLM inference, Hybrid AI, Sovereign AI,
Agentic AI, AI agents, multi-agent orchestration,
enterprise knowledge management, knowledge graphs,
workflow automation, AI governance, LLMOps, MLOps,
DevSecOps, observability, and Kubernetes deployment.

### Project Leadership

Founded, architected, and engineered by:

**Haithim Nasher (هيثم ناشر)**

**Founder, Principal AI Platform Engineer & Lead Architect**

### Official Project Resources

- Repository:
  https://github.com/HSA-AI/HSAAI

- GitHub Organization:
  https://github.com/HSA-AI

- Founder:
  https://github.com/HaithimNasher

- Releases:
  https://github.com/HSA-AI/HSAAI/releases

- GitHub Actions:
  https://github.com/HSA-AI/HSAAI/actions

- Current Release Status:
  `docs/reports/CURRENT_RELEASE_STATUS.md`

### License

HSAAI Enterprise Proprietary Software License.

Copyright (c) 2026 Haithim Nasher.
All Rights Reserved.

Software use, modification, redistribution,
commercial deployment, and intellectual-property
transfer remain subject to the applicable
license terms and lawful authorizations.

Third-party components remain governed
by their respective licenses.

See:

- `LICENSE`
- `AUTHORS.md`
- `CITATION.cff`
- `NOTICE.md`

---

**HSAAI — Hybrid Sovereign Agentic AI**

**Private · Hybrid · Sovereign · Agentic · Enterprise**

**Engineering the Future of Sovereign Enterprise Intelligence.**

Founded & Architected by **Haithim Nasher**.
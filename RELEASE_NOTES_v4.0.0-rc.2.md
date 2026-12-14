# HSAAI v4.1.0 — Release Notes

## Hybrid Sovereign Agentic AI

**Private, Sovereign, Self-Hosted Enterprise AI Platform**

HSAAI (Hybrid Sovereign Agentic AI) is an independent,
private, hybrid, sovereign, and self-hosted Enterprise
AI Platform designed for secure generative AI,
Enterprise RAG, local LLM inference, Agentic AI,
AI agents, multi-agent orchestration, enterprise
knowledge management, knowledge graphs, workflow
automation, AI governance, LLMOps/MLOps, DevSecOps,
observability, and Kubernetes-oriented deployment.

## Project Leadership

HSAAI was conceived, founded, architected, and
engineered by:

**Haithim Nasher (هيثم ناشر)**

**Founder, Principal AI Platform Engineer & Lead Architect**

- **Project:** HSAAI — Hybrid Sovereign Agentic AI
- **Category:** Enterprise AI Platform
- **Founder:** [Haithim Nasher](https://github.com/HaithimNasher)
- **GitHub Organization:** HSA-AI
- **Repository:** https://github.com/HSA-AI/HSAAI

## Release Information

| Area | Status |
| --- | --- |
| Documented Published Release | v4.1.0 |
| Release Name | Enterprise RAG Local Runtime |
| Release Date | 2026-10-22 |
| Release Tag | `v4.1.0` |
| Release Commit | `23c45bb066497d31bbd135bafddc0e3ef5194a91` |
| Release Status | ✅ Published |
| Pull Request | PR #29 |
| Pull Request Validation | ✅ 45/45 successful checks |
| Main Branch Validation | ✅ 6/6 successful workflows |
| Documentation Update | 2026-12-14 |
| External Production Acceptance | ⏳ Pending |

[View HSAAI v4.1.0 Release](https://github.com/HSA-AI/HSAAI/releases/tag/v4.1.0)

## Verified Automated Status

- ✅ GitHub Pull Request Checks: **45/45 successful**
- ✅ Main Branch Workflows: **6/6 successful**
- ✅ Continuous Integration
- ✅ Docker Build Validation
- ✅ Production Image Supply Chain
- ✅ Enterprise RAG Document End-to-End
- ✅ Authenticated Live LLM Answer Quality
- ✅ Retrieval Security Gate
- ✅ Overall AI Quality Gate
- ✅ Kubernetes CI Acceptance

Automated validation applies to the documented release
commit, test configuration, and repository CI environment.

It does not independently establish full production
acceptance on an external enterprise Kubernetes cluster.

## Validated Enterprise AI Quality

| Capability | Validated Result |
| --- | --- |
| Live Local LLM | ✅ PASS |
| Local LLM Runtime | Ollama |
| Validated Model | `qwen2.5:7b-instruct` |
| Enterprise RAG | ✅ End-to-End validated |
| Retrieval Precision | ✅ 100% |
| Retrieval Recall | ✅ 100% |
| Citation Precision | ✅ 100% |
| Citation Recall | ✅ 100% |
| Prompt Injection Accuracy | ✅ 100% |
| LLM Grounded Rate | ✅ 100% |
| Required Fact Recall | ✅ 86.61% |
| Retrieval Security Gate | ✅ PASS |
| Publishable Answer Quality | ✅ PASS |
| Overall AI Quality Gate | ✅ PASS |
| Benchmark Errors | ✅ 0 |

Benchmark percentages describe the documented
controlled HSAAI evaluation suite.

These results do not constitute claims of universal
AI accuracy, unconditional security, or guaranteed
performance across all enterprise deployment scenarios.

## Validated AI Execution Architecture

The documented live Enterprise AI execution path:

**Keycloak / JWT → Security Controls → Enterprise RAG →
Qdrant → Cross-Encoder Relevance Gate → LLM Gateway →
Ollama → qwen2.5:7b-instruct → Grounded Answer →
Citation Validation**

The platform architecture supports secure identity,
enterprise knowledge retrieval, local LLM execution,
retrieval relevance evaluation, grounded answer
generation, and citation validation.

## Kubernetes Runtime Acceptance

### Verified CI Evidence

| Verification | Result |
| --- | --- |
| Kubernetes Runtime Acceptance | ✅ PASS |
| Runtime Environment | Kind CI |
| Kubernetes Version | v1.32.2 |
| Kubernetes Nodes | ✅ 1/1 Ready |
| Helm Runtime Deployment | ✅ PASS |
| Application Deployments | ✅ 12/12 Available |
| Application Pods | ✅ 12/12 Ready |
| Data Plane Pods | ✅ 6/6 Ready |
| Total Pods | ✅ 18/18 Ready |
| Container Restarts | ✅ 0 |
| Internal Service Readiness | ✅ PASS |
| Tested Container Image Tag | `sha-33ff3f81702c` |
| Test Date | 2026-10-22 |
| External Kubernetes Deployment | ⏳ Pending |
| v4.1.0 Image-Specific Runtime Acceptance | Not established by this run |

Engineering evidence:

[GitHub Actions — Run 39791353596](https://github.com/HSA-AI/HSAAI/actions/runs/39791353596)

The documented Kubernetes runtime test was performed
inside an ephemeral Kind cluster in GitHub Actions.

All 12 application deployments became Available,
all 18 application and data-plane Pods were Ready,
and the recorded container restart count was zero.

Transient startup readiness warnings were observed
for some components; subsequent readiness checks passed.

The tested container images used tag
`sha-33ff3f81702c`.

This evidence must not be represented as runtime
validation of the v4.1.0 release images themselves
or as external production Kubernetes acceptance.

## Previous Release Evidence — v4.0.0

| Area | Historical Verified Result |
| --- | --- |
| Release | HSAAI v4.0.0 |
| Release Commit | `80b7806` |
| Final Release Validation | ✅ 32/32 successful |
| Full Backend Coverage | ✅ PASS |
| Python Coverage | ✅ 80.43% |
| Required Coverage Threshold | ✅ ≥80% |
| Security Validation | ✅ PASS |
| Production Dependency Audits | ✅ PASS |
| Authenticated Enterprise E2E | ✅ PASS |
| Production Runtime Parity | ✅ PASS |
| Kubernetes CI Acceptance | ✅ PASS |
| Release Package Hygiene | ✅ PASS |
| Artifact Integrity | SHA-256 recorded |

### Historical Release Artifact

`HSAAI_v4.0.0.zip`

### Historical SHA-256

`4e8e69695537adccbc969c4f7a3047ffd844cc46439d3cc86d055da9b6e9c2d2`

[View HSAAI v4.0.0 Release](https://github.com/HSA-AI/HSAAI/releases/tag/v4.0.0)

## Historical Release Candidate — v4.0.0-rc.2

### Documented Source Snapshot — 2026-09-27

HSAAI `4.0.0-rc.2` represented the documented
release-candidate source for the Enterprise AI
platform before the subsequent v4 release milestones.

### Verified Automated Status

- ✅ GitHub Quality Gates: **6/6 successful**
- ✅ Full Backend Coverage: **PASS**
- ✅ Python Coverage: **80.43%**
- ✅ Required Coverage Threshold: **≥80%**
- ✅ Docker Build Validation
- ✅ Production Dependency Audits
- ✅ Continuous Integration
- ✅ Security Validation

### Historical Coverage

| Metric | Result |
| --- | --- |
| Executable Python Statements | 17,302 |
| Covered Statements | 13,916 |
| Missing Statements | 3,386 |
| Minimum Covered Statements Required | 13,842 |
| Statements Above Required Threshold | 74 |
| Python Coverage | 80.43% |
| Required Coverage Threshold | ≥80% |
| Coverage Gate | PASS |

The required coverage threshold was achieved without
lowering the enforced 80% threshold or excluding
production modules solely to increase coverage.

These coverage figures represent historical
engineering evidence and must not be interpreted
as a new coverage measurement for v4.1.0 without
release-specific validation.

### Historical Release Classification

**Production Candidate**

This classification describes the documented
release-candidate state on 27 September 2026.

## Release Classification

**Validated Enterprise AI Release**

**External Production Acceptance Pending**

HSAAI v4.1.0 represents a documented Enterprise AI
release with successful automated release validation,
authenticated local LLM execution, Enterprise RAG
evaluation, and container image supply-chain checks.

Related Kubernetes runtime evidence establishes
successful acceptance within the documented Kind
CI configuration and tested image configuration.

Final production approval remains dependent on
release-specific and environment-specific operational
acceptance.

## External Production Acceptance Requirements

Final enterprise production acceptance requires:

- Real external Kubernetes cluster deployment.
- Release-image-specific runtime validation.
- Complete Enterprise Stack acceptance.
- Authenticated Enterprise End-to-End testing.
- Production identity and access management.
- RBAC and ABAC validation.
- Tenant isolation validation.
- Service-to-service connectivity.
- Production secrets management and rotation.
- TLS and network security controls.
- Persistent storage and PVC validation.
- Data integrity and recovery validation.
- Performance and scalability testing.
- Enterprise monitoring and alerting.
- Backup and restore validation.
- Disaster recovery acceptance.
- Enterprise security and compliance approval.
- Final operational acceptance.

Automated engineering validation does not replace
these environment-specific deployment requirements.

## Discoverability & Documentation

The HSAAI v4 documentation emphasizes:

- Enterprise Artificial Intelligence
- Hybrid Artificial Intelligence
- Sovereign Artificial Intelligence
- Agentic Artificial Intelligence
- Private Artificial Intelligence
- Self-Hosted Enterprise AI
- Secure Generative AI
- Enterprise Retrieval-Augmented Generation
- Local Large Language Models
- Hybrid Model-Provider Integration
- Arabic Enterprise AI
- Multilingual Enterprise AI
- AI Agents
- Multi-Agent Systems
- Multi-Agent Orchestration
- Enterprise Knowledge Management
- Knowledge Graphs
- Document Intelligence
- Semantic Search
- Hybrid Search
- Vector Search
- LLM Gateway
- Workflow Automation
- AI Governance
- AI Security
- Identity and Access Management
- Model Training and Evaluation
- LLMOps
- MLOps
- DevSecOps
- Enterprise Observability
- Distributed Systems
- Cloud-Native Architecture
- Docker
- Kubernetes
- Helm

## Technology Stack

### AI & Intelligence

**Enterprise RAG · Local LLMs · Hybrid AI · Sovereign AI ·
Agentic AI · AI Agents · Multi-Agent Systems ·
Ollama · Knowledge Graphs · Embeddings · Reranking**

### Backend

**Python · FastAPI · PostgreSQL · Redis · Kafka ·
Qdrant · Neo4j**

### Frontend

**Next.js · TypeScript · Arabic / RTL · Enterprise Web UI**

### Security & Governance

**Keycloak · Vault · JWT · RBAC · ABAC ·
Policy Enforcement · Audit Logging · PII Controls**

### LLMOps & MLOps

**MLflow · Ollama · Model Evaluation · Model Routing ·
Model Training · Model Registry**

### Infrastructure & Observability

**Docker · Docker Compose · Kubernetes · Helm ·
MinIO · Prometheus · Grafana · Loki · Tempo · Thanos**

## Project Documentation

- [README.md](README.md)
- [START_HERE_AR.md](START_HERE_AR.md)
- [QUICKSTART.md](QUICKSTART.md)
- [AUTHORS.md](AUTHORS.md)
- [CHANGELOG.md](CHANGELOG.md)
- [SECURITY.md](SECURITY.md)
- [LICENSE](LICENSE)
- [CITATION.cff](CITATION.cff)
- [NOTICE.md](NOTICE.md)
- [Current Release Status](docs/reports/CURRENT_RELEASE_STATUS.md)

## License & Intellectual Property

**HSAAI Enterprise Proprietary Software License**

Copyright (c) 2026 Haithim Nasher.
All Rights Reserved.

HSAAI is an independent Enterprise AI Platform
founded, architected, and engineered by
Haithim Nasher.

The use, modification, redistribution, commercial
deployment, licensing, and intellectual-property
transfer of proprietary HSAAI components remain
subject to the repository's LICENSE, applicable
law, and valid written agreements.

Third-party components remain governed by their
respective licenses.

See [LICENSE](LICENSE) for complete licensing terms.

## Official Project Resources

- **Official Repository:**
  https://github.com/HSA-AI/HSAAI

- **GitHub Organization:**
  https://github.com/HSA-AI

- **Founder & Lead Architect:**
  https://github.com/HaithimNasher

- **Official Releases:**
  https://github.com/HSA-AI/HSAAI/releases

- **GitHub Actions:**
  https://github.com/HSA-AI/HSAAI/actions

---

## Project Identity

**HSAAI — Hybrid Sovereign Agentic AI**

**Private, Sovereign, Self-Hosted Enterprise AI Platform**

**Private · Hybrid · Sovereign · Agentic · Enterprise**

Engineering the Future of Sovereign Enterprise Intelligence.

هندسة مستقبل الذكاء الاصطناعي المؤسسي السيادي.

Founded, Architected & Engineered by:

**Haithim Nasher (هيثم ناشر)**

**Founder, Principal AI Platform Engineer & Lead Architect**

---
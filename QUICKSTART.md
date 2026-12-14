# HSAAI — Quick Start (v4.1.0)

### Hybrid Sovereign Agentic AI
### Private, Sovereign, Self-Hosted Enterprise AI Platform

> HSAAI is an independent, modular Enterprise AI Platform
> designed for private, hybrid, sovereign, and self-hosted
> artificial intelligence infrastructure, Enterprise RAG,
> local LLM inference, Agentic AI, multi-agent orchestration,
> enterprise knowledge management, and AI governance.

> Founded, architected, and engineered by
> **Haithim Nasher (هيثم ناشر)** —
> **Founder, Principal AI Platform Engineer & Lead Architect**.

---

> **Documented published release:** `v4.1.0`
>
> **Release name:** Enterprise RAG Local Runtime
>
> **Release date:** 22 October 2026
>
> **Documentation update:** 14 December 2026
>
> **Validated release status:** Continuous Integration,
> Docker Build Validation, Enterprise RAG End-to-End,
> Authenticated Live LLM Answer Quality, and Production
> Image Supply Chain — PASS, as reported in the release records.
>
> **Historical backend coverage:** 80.43% — v4.0.0
>
> **Required coverage threshold:** ≥80%
>
> **Kubernetes Runtime Acceptance:** PASS — documented
> Kind CI environment and tested image configuration.
>
> **External Production Acceptance:** Pending.

Automated validation does not replace real external
Kubernetes deployment, release-image-specific runtime
validation, security approval, or full production acceptance.

This guide follows the Ollama-based, Compose-first
platform architecture.

Verify commands, paths, environment variables, and service
configuration against the selected release before deployment.

---

## 0. المتطلبات | Requirements

| Requirement | Notes |
|-------------|-------|
| Operating System | Linux recommended |
| Docker Engine | Docker 24+ — verify release compatibility |
| Docker Compose | Compose v2 |
| RAM | 32GB+ — 64GB recommended |
| Disk | 50GB+ — models and persistent data volumes |
| CPU | Multicore 64-bit processor recommended |
| GPU | Optional — NVIDIA GPU with Container Toolkit |
| Git | Repository and version management |
| Network | Required for initial dependency and model downloads |
| Security | Strong credentials and controlled network access |

The actual infrastructure requirements depend on the
selected deployment profile, concurrent users, model size,
document volume, and enterprise workloads.

### Environment Verification

```bash
docker --version
docker compose version
git --version
```

Optional NVIDIA GPU verification:

```bash
nvidia-smi
```

GPU acceleration requires compatible drivers,
container runtime configuration, and GPU support
in the selected deployment profile.

---

## 1. الحصول على المشروع | Repository Setup

```bash
git clone https://github.com/HSA-AI/HSAAI.git

cd HSAAI
```

For a reproducible deployment, select the documented release:

```bash
git fetch --tags

git checkout v4.1.0
```

Verify the selected version:

```bash
git describe --tags --always

git rev-parse HEAD
```

Documented v4.1.0 release commit:

```text
23c45bb066497d31bbd135bafddc0e3ef5194a91
```

Official release:

https://github.com/HSA-AI/HSAAI/releases/tag/v4.1.0

> Access to the source repository does not independently
> grant permission for commercial deployment, modification,
> redistribution, or other restricted activities.
>
> Review LICENSE before using proprietary HSAAI components.

---

## 2. Compose — المسار الأساسي | Primary Deployment

Docker Compose is the primary local and development
deployment path documented for HSAAI.

### 2.1 Environment Configuration

```bash
cp .env.example .env

chmod 600 .env
```

Configure the required secrets in `.env`.

Required at minimum, according to the supplied
platform configuration:

```text
POSTGRES_PASSWORD
KEYCLOAK_ADMIN_PASSWORD
MINIO_ROOT_PASSWORD
GRAFANA_PASSWORD
SESSION_SECRET
NEO4J_PASSWORD
```

For private, local-model operation:

```env
INTERNAL_ONLY_MODE=true
```

No external model-provider credentials should be required
for the documented internal-only AI execution path.

Never publish real credentials, access tokens,
private keys, or production secrets.

Validate the Compose configuration:

```bash
docker compose config --quiet
```

### 2.2 Start the Enterprise Stack

```bash
./start.sh
```

The documented startup script validates the Compose
configuration and starts the platform stack.

GPU-specific overrides may be enabled when a
supported NVIDIA runtime is available.

Alternatively, start the configured Compose stack directly:

```bash
docker compose up -d
```

### 2.3 Verify Service Status

```bash
docker compose ps
```

Check all configured containers:

```bash
docker compose ps --all
```

View recent logs when required:

```bash
docker compose logs --tail=100
```

### 2.4 Health Verification

```bash
# API Gateway
curl -fsS http://localhost:8000/health

# Backend Core — loopback access
curl -fsS http://localhost:8001/health
```

Health endpoints must be interpreted together with
container status, readiness checks, authentication,
and service-to-service connectivity.

A successful health response alone does not establish
full production readiness.

---

### المنافذ بعد الإقلاع | Default Service Endpoints

| URL / Port | Service |
|------------|---------|
| http://localhost:3000 | Enterprise Web UI — Next.js |
| http://localhost:8000 | API Gateway |
| http://localhost:8001 | Backend Core — loopback only |
| http://localhost:8080 | Keycloak Admin Console |
| http://localhost:3001 | Grafana |
| http://localhost:9001 | MinIO Console — loopback |
| 5432 | PostgreSQL — loopback only |
| 6379 | Redis — loopback only |
| 6333 | Qdrant — loopback only |
| 7687 | Neo4j — loopback only |
| 9092 | Kafka — loopback only |

The actual exposed endpoints depend on the selected
Compose configuration and deployment profile.

Verify published ports before allowing network access.

Database services, administrative interfaces,
model endpoints, and internal infrastructure should
not be exposed directly to untrusted networks.

---

## 3. Local LLM Runtime — Ollama

HSAAI supports local Large Language Model inference
through an Ollama-based runtime and the LLM Gateway.

### Default Documented Model

```text
qwen2.5:7b-instruct
```

### 3.1 Download the Model

```bash
docker compose exec ollama \
  ollama pull qwen2.5:7b-instruct
```

Alternatively, where the documented bootstrap script
is available in the selected release:

```bash
bash scripts/bootstrap_ollama_models.sh
```

### 3.2 Verify Installed Models

```bash
docker compose exec ollama ollama list
```

### 3.3 Test Local Inference

```bash
docker compose exec ollama \
  ollama run qwen2.5:7b-instruct
```

Example:

```text
Explain sovereign enterprise AI in three sentences.
```

Exit the interactive model session when finished:

```text
/bye
```

This verifies basic local inference only.

Authenticated Enterprise RAG, citation validation,
retrieval security, and application integration
require separate end-to-end testing.

### Internal-Only AI Execution

```env
INTERNAL_ONLY_MODE=true
```

In the documented internal-only configuration,
the LLM Gateway is intended to avoid external
model-provider calls.

External provider credentials, including
`OPENAI_API_KEY`, should remain unused by the
internal-only LLM Gateway execution path unless
the configuration is explicitly changed.

Verify actual outbound connectivity and policy
enforcement before deploying sensitive workloads.

> Internal-only model execution does not automatically
> establish complete network isolation.
>
> Initial image and model downloads may require
> external network access.

---

## 4. Enterprise RAG — Validated AI Path

The documented HSAAI live AI execution path is:

```text
Keycloak / JWT
       |
       v
Security Controls
       |
       v
Enterprise RAG
       |
       v
Qdrant Retrieval
       |
       v
Cross-Encoder Relevance Gate
       |
       v
LLM Gateway
       |
       v
Ollama
       |
       v
qwen2.5:7b-instruct
       |
       v
Grounded Answer
       |
       v
Citation Validation
```

### Documented AI Quality Results

| Capability | Validated Result |
|------------|------------------|
| Live Local LLM | PASS |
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

These results describe the documented controlled
HSAAI evaluation suite.

They do not establish universal AI accuracy,
unconditional security, or guaranteed performance
for all enterprise datasets and deployment environments.

---

## 5. النشر بدون Docker | Native Deployment

HSAAI includes a documented native deployment path
for selected platform components.

```bash
cp deployment/native/env.native.example .env.native

chmod 600 .env.native
```

Configure all required credentials and service settings
before starting the native runtime.

```bash
./deployment/native/hsaai-ctl start

./deployment/native/hsaai-ctl status
```

The documented native runtime includes:

- PostgreSQL
- Redis
- Qdrant
- Backend services
- Enterprise Web UI

The exact service set depends on the selected
native deployment configuration.

### Fail-Closed Configuration

The native startup process is documented to reject
missing or invalid required environment configuration.

This behavior is intentional.

Production security controls must not be disabled
to bypass startup validation.

### Isolated Demonstration Environments

The following option is restricted to explicitly
isolated demonstration environments:

```env
HSAAI_ALLOW_INSECURE_DEMO=1
```

Never enable insecure demonstration modes in
production or publicly accessible environments.

### Systemd Deployment

The documented enterprise systemd installer is:

```text
deployment/production/install-systemd-units.sh
```

Review the installation script, service identities,
filesystem permissions, environment configuration,
and security restrictions before execution.

The demonstration identity provider must remain
disabled in production.

```env
HSAAI_ENABLE_DEMO_IDP=0
```

---

## 6. قاعدة البيانات | Data Infrastructure

HSAAI integrates relational databases, vector
databases, caching, and secrets-management components.

### Database Initialization

```bash
make init-db
```

The documented database initialization includes
Alembic migrations, indexes, constraints, and
Row-Level Security where implemented.

### Qdrant Initialization

```bash
make init-qdrant
```

### Vault Initialization

```bash
make init-vault
```

Vault credentials and AppRole secrets must be
managed securely and must not be printed in
public logs or committed to source control.

The documented production backend performs
database schema validation during startup.

Do not bypass migration, schema, or database
security requirements.

Before executing migrations in an existing
enterprise environment, verify backup,
rollback, and data recovery procedures.

---

## 7. التطوير اليومي | Development Workflow

### Frontend Development

```bash
(
  cd apps/web

  npm ci

  npm run dev
)
```

Default frontend endpoint:

```text
http://localhost:3000
```

### Frontend Validation

From the project root, in a separate terminal:

```bash
(
  cd apps/web

  npm run lint

  npm run type-check

  npm test
)
```

### Backend Development

From the project root:

```bash
python3 -m venv .venv-backend

source .venv-backend/bin/activate

pip install -r services/backend_core/requirements.txt
```

### Local Demonstration Backend

```bash
PYTHONPATH=. uvicorn _demo_oidc_shim:app \
  --host 127.0.0.1 \
  --port 8000
```

The demonstration OIDC shim is restricted to
local development and isolated testing.

It must not replace production authentication
or the enterprise identity provider.

### Backend Tests

```bash
pip install -r tests/requirements.txt
```

```bash
pytest tests/ \
  -p no:cacheprovider \
  --no-cov \
  -q \
  --ignore=tests/e2e \
  --ignore=tests/load
```

This command runs the selected backend test suite
without measuring coverage and excludes the E2E
and load-testing directories.

It does not independently satisfy the full backend
coverage gate or production acceptance requirements.

### End-to-End Testing

Install the required Playwright browser using
the appropriate project test environment:

```bash
playwright install chromium
```

The platform stack and required services must be
running before authenticated end-to-end testing.

Refer to the repository test configuration for
release-specific E2E execution commands.

### Historical Coverage Evidence

| Metric | Historical Result |
|--------|-------------------|
| Release | v4.0.0 |
| Python Coverage | 80.43% |
| Required Coverage | ≥80% |
| Coverage Gate | PASS |
| Final Release Validation | 32/32 successful |

Historical coverage results must not be represented
as new coverage measurements for v4.1.0 without
a release-specific verification run.

---

## 8. الهوية التجريبية | Demo Identity Provider

The documented demonstration identity provider is:

```text
deployment/native/mock-keycloak.js
```

### Demonstration Roles

| User | Role |
|------|------|
| demo.admin | hsaai_admin |
| demo.user | ai_user |

The demonstration administrator password is
configured through:

```text
MOCK_IDP_ADMIN_PASSWORD
```

Set a unique demonstration password before
starting the isolated demo identity provider.

Never reuse demonstration credentials in:

- Production environments
- Enterprise deployments
- Publicly accessible environments
- Customer systems
- Shared infrastructure

The production identity architecture uses
the configured enterprise identity provider,
including Keycloak in the documented deployment.

Production access must enforce appropriate
authentication, authorization, role-based access,
and tenant isolation policies.

---

## 9. Kubernetes Deployment

HSAAI includes Kubernetes-oriented deployment
and Helm infrastructure.

### Deployment Assets

```text
infrastructure/kubernetes/
infrastructure/helm/
```

### Documented Kubernetes Runtime Evidence

| Verification | Result |
|--------------|--------|
| Runtime Environment | Kind CI |
| Kubernetes Version | v1.32.2 |
| Kubernetes Nodes | 1/1 Ready |
| Helm Runtime Deployment | PASS |
| Application Deployments | 12/12 Available |
| Application Pods | 12/12 Ready |
| Data Plane Pods | 6/6 Ready |
| Total Pods | 18/18 Ready |
| Container Restarts | 0 |
| Internal Readiness Probes | PASS |
| Tested Image Tag | sha-33ff3f81702c |
| Test Date | 2026-10-22 |
| External Cluster Acceptance | PENDING |

Engineering evidence:

https://github.com/HSA-AI/HSAAI/actions/runs/39791353596

The documented test used an ephemeral Kind
Kubernetes cluster within GitHub Actions.

The tested image tag was:

```text
sha-33ff3f81702c
```

This evidence must not be represented as
runtime acceptance of the v4.1.0 release
images themselves or as external production
Kubernetes acceptance.

### External Production Requirements

Production deployment should provide:

- Approved immutable container images
- Secure secrets management
- Persistent storage and PVCs
- Resource requests and limits
- Readiness and liveness probes
- Ingress and TLS
- Network policies and controls
- Identity and access management
- Tenant isolation
- Monitoring and alerting
- Backup and restore
- Disaster recovery
- Enterprise security approval
- Operational acceptance

> Real external Kubernetes cluster acceptance
> remains a separate environment-specific
> deployment gate.

---

## 10. Security & Production Guidelines

Before deploying HSAAI in an enterprise environment:

- Replace demonstration credentials.
- Disable insecure demonstration modes.
- Configure strong production secrets.
- Verify authentication and authorization.
- Restrict internal service exposure.
- Configure TLS and network security.
- Review tenant isolation policies.
- Protect enterprise knowledge and documents.
- Validate model-provider access policies.
- Verify persistent data storage.
- Configure audit logging.
- Configure monitoring and alerting.
- Test backup and restoration.
- Review applicable third-party licenses.
- Obtain required enterprise deployment authorization.
- Complete environment-specific production acceptance.

Never commit:

```text
.env
.env.native
Production passwords
API keys
Access tokens
Private keys
Vault credentials
Database credentials
Customer information
```

See:

- `SECURITY.md`
- `docs/security/`
- `runbooks/`

---

## 11. Termux & Mobile Development

Termux may be used for repository management,
Git operations, documentation editing, and
selected development activities.

Examples:

```bash
git --version

git status

git pull

git log -1
```

Termux without a compatible Docker daemon
is not considered a supported production
container runtime environment.

Full enterprise runtime validation should
be performed on a compatible Linux host,
virtual machine, or Kubernetes infrastructure.

---

## 12. مراجع سريعة | Quick References

### Project Documentation

- [README.md](README.md)
- [START_HERE_AR.md](START_HERE_AR.md)
- [CHANGELOG.md](CHANGELOG.md)
- [SECURITY.md](SECURITY.md)
- [LICENSE](LICENSE)
- [AUTHORS.md](AUTHORS.md)
- [CITATION.cff](CITATION.cff)
- [NOTICE.md](NOTICE.md)

### Engineering Documentation

- [Documentation](docs/)
- [Engineering Benchmarks](benchmarks/)
- [AI Evaluations](evals/)
- [Automated Tests](tests/)
- [Operational Runbooks](runbooks/)
- [Deployment Assets](deployment/)
- [Current Release Status](docs/reports/CURRENT_RELEASE_STATUS.md)

### Environment Configuration

The following configuration files are referenced
by the existing platform documentation:

```text
.env.example
.env.production.example
deployment/native/env.native.example
```

Other deployment-specific environment templates
should be verified against the selected release.

### Operational Runbooks

```text
runbooks/RUNBOOK-01-postgres-down.md
...
runbooks/RUNBOOK-10-tenant-isolation-breach.md
```

### Official Engineering Resources

- Repository:
  https://github.com/HSA-AI/HSAAI

- Releases:
  https://github.com/HSA-AI/HSAAI/releases

- GitHub Actions:
  https://github.com/HSA-AI/HSAAI/actions

- Founder:
  https://github.com/HaithimNasher

---

## 13. License & Intellectual Property

HSAAI — Hybrid Sovereign Agentic AI

Copyright (c) 2026 Haithim Nasher.
All Rights Reserved.

The proprietary components of HSAAI are governed by:

**HSAAI Enterprise Proprietary Software License**

Software use, modification, commercial deployment,
redistribution, and intellectual property transfer
remain subject to the applicable license terms,
lawful permissions, and separate valid agreements.

Third-party components remain governed by
their respective licenses.

See [LICENSE](LICENSE) for complete terms.

---

## Project Identity

**HSAAI**

**Hybrid Sovereign Agentic AI**

**Private · Hybrid · Sovereign · Agentic · Enterprise**

Engineering the Future of Sovereign Enterprise Intelligence.

هندسة مستقبل الذكاء الاصطناعي المؤسسي السيادي.

Founded, Architected & Engineered by:

**Haithim Nasher (هيثم ناشر)**

**Founder, Principal AI Platform Engineer & Lead Architect**

Official Repository:
https://github.com/HSA-AI/HSAAI

---
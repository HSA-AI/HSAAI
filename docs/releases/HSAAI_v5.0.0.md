# HSAAI v5.0.0 — Sovereign Intelligence Edition

**Hybrid Sovereign Agentic AI** — Sovereign Enterprise AI Platform.

## Release scope

- Independent HSAAI identity, official logo and SEDS design tokens.
- HSAAI Dialogue: local Arabic neural dialogue inference.
- HSAAI Intent: local advisory neural intent classification; no direct execution authorization.
- HSAAI Knowledge: enterprise RAG integration, not a separately trained generative model.
- Enterprise chat engine selection and authenticated API Gateway routes.
- Tailwind opacity compatibility and aligned Python, Web and Mobile version metadata.

## Validation and limitations

Source release acceptance requires successful selected GitHub Actions and PR checks. See PR #35 and the associated run logs for evidence at the release commit.

Runtime smoke tests are not statistical model-quality benchmarks. This release does not establish production deployment readiness, a live LLM answer-quality score, mobile production domain/TLS configuration, or exhaustive security assurance. Visual acceptance and additional role/tenant and adversarial coverage must be evaluated separately where not covered by the recorded tests.

## Integrity and licensing

SHA256SUMS.txt lists regular tracked files, excluding itself and symbolic links. Verify with `sha256sum -c SHA256SUMS.txt` from the source root. The checksum list is not a cryptographic signature or build attestation.

Refer to the applicable LICENSE, AUTHORS.md, NOTICE.md and third-party terms. Public availability does not transfer intellectual property or establish third-party redistribution rights.

Previous releases remain historical records. This is a source release, not certification of production container images.

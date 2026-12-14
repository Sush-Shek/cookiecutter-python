# Python standards for {{ cookiecutter.project_slug }}

These rules apply to every Python project generated from the `cookiecutter-python` templates, whether bootstrapped with the Cookiecutter CLI or through the delivery onboarding agent. Each rule names the tool that enforces it in CI and in pre-commit.

| Rule | Enforced by |
|---|---|
| src layout; package name equals project name with underscores | see tool set below |
| Python {{ cookiecutter.python_version }}; type annotations on every public function; Google docstrings | see tool set below |
| Validate every input and output with Pydantic models; no untyped dicts across boundaries | see tool set below |
| No secrets in code or config files; secrets arrive through environment from Key Vault | see tool set below |
| Structured JSON logs with trace and request correlation; never log secrets or personal data | see tool set below |
| Every HTTP service exposes /healthz and /readyz and emits OpenTelemetry spans | see tool set below |
| Errors are typed exceptions handled at the boundary; no bare except; no silent failure | see tool set below |
| Cyclomatic complexity per function at most 10 (radon rank B); maintainability index at least 20 (radon rank A) | see tool set below |
| Docstring coverage at least 90%; no dead code (vulture 80%); no print or debugger calls | see tool set below |
| Tests mirror the source tree; unit tests are hermetic; integration tests are marked | see tool set below |
| Conventional commits; signed, tagged releases; SBOM published with every image | see tool set below |
| Container runs as non-root with dropped capabilities; images pinned and scanned | see tool set below |
| Infrastructure as code only; no manual changes in Azure; one Terraform workspace per environment | see tool set below |
| Deployment through the pipeline only, environment by environment, with approvals before prod | see tool set below |

## Tool set

- uv (dependency and environment manager, locked)
- Ruff (lint and format, strict rule set)
- mypy --strict (static types, pydantic plugin)
- pytest + pytest-cov (coverage gate 85%) + Hypothesis
- Bandit (SAST) + pip-audit (dependency CVEs)
- Gitleaks (secrets) + Trivy (filesystem and image) + Hadolint
- Checkov (Terraform and Helm) + helm lint + terraform validate
- Syft (CycloneDX SBOM) + cosign (image signing)
- pre-commit (same gates locally)
- structlog JSON logging + OpenTelemetry (OTLP)
- Docker multi-stage, non-root, read-only root filesystem
- Helm chart with HPA, PDB, NetworkPolicy, workload identity
- Terraform azurerm (AKS, ACR, Key Vault, Log Analytics, App Insights)
- GitHub Actions (GitLab CI mirror included)

## Pipeline stages

1. lint (ruff check, ruff format --check)
2. typecheck (mypy --strict)
3. test (pytest, coverage >= 85%, junit report)
4. clean-code (radon, vulture, interrogate, forbidden calls)
5. sast (bandit) and dependency audit (pip-audit)
6. secrets scan (gitleaks)
7. container build, hadolint, trivy image scan, sbom, cosign sign
8. iac scan (checkov, terraform validate, helm lint)
9. deploy dev (helm --atomic) and smoke test
10. deploy test and integration tests
11. deploy prod after approval and post-deploy verification

Additional tools may be introduced only when a rule above cannot be met with this set, and the introduction must be recorded in this file.

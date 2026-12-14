# Changelog

All notable changes to the templates are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/). One version number covers all four templates.

## [Unreleased]

## [0.1.0] - 2026-12-14

First release: four Cookiecutter templates converted from the delivery onboarding agent's
built-in Jinja templates, each selected with `--directory`.

### Added

- `service/`: FastAPI service with Dockerfile, Helm chart, Terraform (Azure), GitHub Actions CI and CD, GitLab CI mirror.
- `cli/`: command-line tool with console script and a tag-triggered release workflow.
- `worker/`: background worker with Dockerfile and a minimal Helm chart.
- `library/`: importable package with a tag-triggered release workflow.
- Shared in every template: `pyproject.toml` tool configuration (Ruff, mypy `--strict`, pytest with an 85 % coverage gate, Bandit), `scripts/clean_code_check.py`, pre-commit, Gitleaks configuration, `docs/STANDARDS.md`, `SECURITY.md`, `CODEOWNERS`, structured logging and OpenTelemetry wiring.
- Pre-generation hook that validates `project_slug`, `package_name`, `github_owner`, `description` and `owner`; post-generation hook that writes `.template-provenance.json`.
- Template pipeline (`verify-templates`) that bakes every kind and runs the generated project's gates on every push, pull request, weekly and before each release; `release` workflow for `vX.Y.Z` tags.
- Test harness (`tests/test_bake.py`) and `scripts/bake_all.sh`.

### Changed relative to the agent's built-in templates

- The `worker` chart ships the ServiceAccount, HorizontalPodAutoscaler, NetworkPolicy and `values-{dev,test,prod}.yaml` that its Deployment and `cd.yml` already referenced, and the worker has a `.dockerignore`.
- The `Dockerfile` copies `README.md` into the builder stage; the build failed without it (hatchling validates the readme).
- `ci.yml`: `GITHUB_TOKEN` expression quoted so the file is valid YAML (`check-yaml` rejected it).
- `.pre-commit-config.yaml`: `ruff-pre-commit` moved from v0.6.9 to v0.17.7 (the `ANN101` rule the old hook enforced no longer exists) and the hook id is `ruff-check`; `check-yaml` skips the Helm templates.
- Helm: `imagePullPolicy: Always`; Checkov skips are recorded next to the code (`checkov.io/skipN` annotations, `#checkov:skip=` comments) so that the Checkov gate in `ci.yml` passes.
- Ruff, Bandit and formatting findings in `worker.py` and `tests/unit/test_logging.py` fixed (`# nosec B108`, unused `noqa`, line length).
- Free text (`description`, `owner`) is escaped for TOML, YAML, Dockerfile labels and Python string literals.

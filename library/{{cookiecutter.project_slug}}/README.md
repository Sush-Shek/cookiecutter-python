# {{ cookiecutter.project_slug }}

{{ cookiecutter.description }}

Owner: **{{ cookiecutter.owner }}**. Data classification: **{{ cookiecutter.data_class }}**. Generated from the `cookiecutter-python` `library` template v{{ cookiecutter._template_version }} (see `.template-provenance.json`) and reviewed by the owning team before first release.

## Quick start

```bash
uv sync --all-extras --dev
uv run pre-commit install
uv run pytest
uv run python -c "import {{ cookiecutter.package_name }}"
```

## Quality and security gates

Every pull request runs the stages below (see `.github/workflows/ci.yml`; the GitLab mirror is `.gitlab-ci.yml`):

- lint (ruff check, ruff format --check)
- typecheck (mypy --strict)
- test (pytest, coverage >= 85%, junit report)
- clean-code (radon, vulture, interrogate, forbidden calls)
- sast (bandit) and dependency audit (pip-audit)
- secrets scan (gitleaks)
- container build, hadolint, trivy image scan, sbom, cosign sign
- iac scan (checkov, terraform validate, helm lint)
- deploy dev (helm --atomic) and smoke test
- deploy test and integration tests
- deploy prod after approval and post-deploy verification

Run them locally with `uv run pre-commit run --all-files` and `uv run python scripts/clean_code_check.py`.

## Standards

The rules this project follows and the tool that enforces each are in [docs/STANDARDS.md](docs/STANDARDS.md).


## Configuration

See `.env.example`. All settings are validated at start-up by `src/{{ cookiecutter.package_name }}/config.py`.

# cookiecutter-python

[![verify-templates](https://github.com/Sush-Shek/cookiecutter-python/actions/workflows/verify-templates.yml/badge.svg)](https://github.com/Sush-Shek/cookiecutter-python/actions/workflows/verify-templates.yml)

Cookiecutter templates for Python projects that start with the delivery standard already in place: strict typing and linting, a coverage gate, security scanning, hardened containers, Helm and Terraform, and a CI/CD pipeline that mirrors the same gates locally (pre-commit) and remotely (GitHub Actions, with a GitLab mirror).

One repository holds **four independent templates**, one per kind of project. You pick one with `--directory`:

| Directory | Kind | What you get |
|---|---|---|
| [`service/`](service) | HTTP service | FastAPI application factory (`/healthz`, `/readyz`, a validated `/api/v1/echo` route, OpenTelemetry instrumentation), multi-stage non-root `Dockerfile`, a Helm chart (Deployment, Service, Ingress, HPA, PDB, NetworkPolicy, ServiceAccount with Azure workload identity, `values-{dev,test,prod}.yaml`), Terraform for Azure (resource group, Key Vault, managed identity with federated credential, Application Insights, `env/*.tfvars`), CI and CD |
| [`cli/`](cli) | Command-line tool | `argparse` + Pydantic options with explicit exit codes, a console script entry point, CI, and a release workflow that builds the wheel and publishes it on tags |
| [`worker/`](worker) | Background worker | Graceful worker loop with backoff and a health file, `Dockerfile`, a minimal Helm chart (Deployment without a Service, ServiceAccount, HPA, NetworkPolicy, per-environment values), CI and CD |
| [`library/`](library) | Importable package | Pydantic-validated public API with a property-based test (Hypothesis), CI, and a release workflow that builds the wheel and publishes it on tags |

Every template also contains: `pyproject.toml` (uv, Ruff, mypy `--strict`, pytest with an 85 % coverage gate, Bandit), `scripts/clean_code_check.py` (complexity, maintainability, dead code, docstring coverage, forbidden calls), `.pre-commit-config.yaml`, `.github/workflows/ci.yml` and `cd.yml`, `.gitlab-ci.yml`, `docs/STANDARDS.md` (the rules and the tool enforcing each), `SECURITY.md`, `.gitleaks.toml`, `CODEOWNERS`, structured JSON logging with trace correlation and OpenTelemetry wiring, and a `.template-provenance.json` that records which template, version and inputs produced the project.

## Use it

You need [uv](https://docs.astral.sh/uv/) (or any way of running [Cookiecutter](https://cookiecutter.readthedocs.io/) 2.6 or newer).

```bash
# Interactive: Cookiecutter asks for each variable. Pin a release tag with --checkout.
uvx cookiecutter gh:Sush-Shek/cookiecutter-python --directory service --checkout v0.1.0

# Non-interactive, for scripts and pipelines
uvx cookiecutter https://github.com/Sush-Shek/cookiecutter-python \
  --directory service --checkout v0.1.0 --no-input \
  project_name="Orders API" description="Order intake service." \
  owner=payments-team data_class=confidential github_owner=my-org python_version=3.12
```

Replace `service` with `cli`, `worker` or `library`. The project is created in `./<project_slug>/`; the post-generation hook prints the next steps:

```bash
cd orders-api
git init -b main
uv sync --all-extras --dev
uv run pre-commit install
uv run pytest
uv run python scripts/clean_code_check.py
```

Always pass `--checkout <tag>` when you script this. Without it Cookiecutter uses the default branch, which can change between runs (see [Versioning](#versioning)).

### From the delivery onboarding agent

The agent does not carry templates of its own. It fetches this repository at a pinned ref, bakes the template for the requested kind as a dry run to show the file list, and bakes it again once the user accepts. Point it at a release:

```bash
TEMPLATE_PYTHON_REPO=https://github.com/Sush-Shek/cookiecutter-python   # the default
TEMPLATE_PYTHON_REF=v0.1.0                                               # pin a tag in production
```

The agent calls the equivalent of `cookiecutter <repo> --directory <kind> --no-input` and passes `project_name`, `project_slug`, `package_name`, `description`, `owner`, `data_class` and `python_version`; `github_owner` keeps its default unless the agent is extended to pass it. The directory names (`service`, `cli`, `worker`, `library`) are part of the contract: do not rename them.

## Variables

Every template has the same keys in `cookiecutter.json`; only the defaults of `project_name` and `description` differ per kind.

| Variable | Default | Meaning |
|---|---|---|
| `project_name` | `My Service` (`My Tool`, `My Worker`, `My Library`) | Human-readable name; the slug is derived from it |
| `project_slug` | `project_name` lower-cased, spaces and `_` replaced by `-` | Repository, directory, distribution, image, Helm release and Kubernetes namespace name. Must match `^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$` |
| `package_name` | `project_slug` with `-` replaced by `_` | Importable package under `src/`. Must be an ASCII Python identifier and not a keyword |
| `description` | kind-specific sentence | One line (at most 500 characters) used in `pyproject.toml`, the README, the Dockerfile label and the Helm chart |
| `owner` | `platform-team` | Owning team: README, SECURITY.md, `authors`, Terraform `owner` tag |
| `data_class` | `internal` | One of `internal`, `public`, `confidential`, `restricted`. `confidential` and `restricted` turn public network access of the Key Vault off (service) |
| `python_version` | `3.12` | `3.12` or `3.13`; drives `requires-python`, Ruff, mypy, the base images and CI |
| `github_owner` | `my-org` | GitHub user, organisation or `organisation/team` that owns the code: `CODEOWNERS` contains `* @<github_owner>` |
| `_template_version` | `0.1.0` | Private. The version of this template, printed in the README and recorded in the provenance file. Always equals the release tag |
| `_copy_without_render` | `[]` | Private. Empty on purpose: Helm and GitHub Actions expressions are protected with `{% raw %}` blocks instead |

**Passing values programmatically.** Cookiecutter renders every variable value as a Jinja template *before* the hooks run, and its environment is not sandboxed: a `description` of `{{ 7*7 }}` becomes `49`, and attribute access can reach arbitrary Python. The template cannot defend against this itself, so callers that forward user-supplied text (the onboarding agent forwards the project description) must reject or neutralise `{{`, `{%` and `{#` in every value before passing it as `extra_context` or as a `key=value` argument. Plain text, quotes, colons, brackets and backslashes are safe: the templates escape them where they land in TOML, YAML, Dockerfile labels and Python strings.

Invalid values are rejected by `hooks/pre_gen_project.py` before anything is written; the message names the variable and the rule. `hooks/post_gen_project.py` then writes `.template-provenance.json` (template, kind, version, repository, the public variables, UTC timestamp; machine-specific paths are never recorded, and `SOURCE_DATE_EPOCH` is honoured for reproducible output).

## Versioning

- Releases are **semantic version tags `vX.Y.Z`** on this repository. The four templates are released together and share one version, stored in `_template_version` of every `cookiecutter.json`.
- **Consumers pin a tag** (`--checkout v0.1.0`, `TEMPLATE_PYTHON_REF=v0.1.0`). `main` is where development happens; it is verified on every push but is not a stable reference.
- **Major**: a change that makes existing consumers' automation or expectations break, such as renaming or removing a template directory or a variable, changing a variable's meaning, or raising the minimum Python version. **Minor**: new files, gates or variables with defaults, or newly supported Python versions. **Patch**: fixes to generated content and to the template pipeline.
- Releasing is a tag push: the `release` workflow checks that the tag equals `_template_version` and has a `CHANGELOG.md` entry, re-runs the full verification and creates the GitHub release. See [CONTRIBUTING.md](CONTRIBUTING.md).
- Generated projects keep working without the template: they do not reference this repository. Provenance (`.template-provenance.json`) tells you which version a project started from, so you can review the [CHANGELOG](CHANGELOG.md) when you want to adopt newer gates.

## The template pipeline

A template that is not tested rots. `.github/workflows/verify-templates.yml` makes the repository check its own state on every push and pull request, every Monday at 06:00 UTC (to catch upstream drift: new tool releases, changed actions or providers), on demand, and before every release.

1. **harness**: `uv sync`, Ruff, and `pytest tests/` (`tests/test_bake.py` bakes all four templates through the Cookiecutter API and checks the file set, unrendered Jinja, TOML/YAML/Python validity, provenance, variable handling, hostile free text, the pre-generation hook, and that files shared between templates stay identical).
2. **bake-and-gate** (matrix: `service`, `cli`, `worker`, `library`): bake with the real CLI, then run the generated project's own gates: `uv sync`, Ruff check and format, mypy, pytest, the clean-code gate, Bandit, pip-audit, and `pre-commit run --all-files`; for `service` and `worker` also Hadolint, `docker build`, a container start check, a Trivy filesystem scan, `helm lint --strict` for every values file and Checkov on the chart; for `service` also `terraform fmt`, `init` and `validate` and Checkov on the Terraform; and `actionlint` on the generated workflows.
3. **aggregate** (`Templates verified`): fails unless every job above succeeded; use it as the required status check.

Run the first part locally with `uv sync && uv run pytest`, and bake everything for inspection with `scripts/bake_all.sh` (output in `./build/`).

## Repository layout

```text
service/  cli/  worker/  library/      one Cookiecutter template each
  cookiecutter.json
  hooks/pre_gen_project.py             validates the context
  hooks/post_gen_project.py            writes .template-provenance.json, prints next steps
  {{cookiecutter.project_slug}}/       the generated project
tests/test_bake.py                     bakes every template and checks the result
scripts/bake_all.sh                    bakes all four into ./build
.github/workflows/verify-templates.yml bake-and-gate pipeline (push, PR, weekly, manual, reusable)
.github/workflows/release.yml          tag vX.Y.Z -> verification -> GitHub release
pyproject.toml                         test harness dependencies only (not a package)
```

## License

Apache License 2.0, see [LICENSE](LICENSE). Projects generated from the templates are yours; the templates do not add a license file to them.

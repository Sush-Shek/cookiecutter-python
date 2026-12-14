# Contributing

Thanks for improving the templates. The rule of this repository is simple: **a template change is done when the generated project passes its own gates**. The `verify-templates` pipeline checks that on every push and pull request; run the fast part of it locally before you push.

## Set up

You need [uv](https://docs.astral.sh/uv/), Git and Bash. Docker, Helm, Terraform or OpenTofu and Hadolint are optional locally (CI runs them).

```bash
uv sync                      # Cookiecutter, pytest, PyYAML, Ruff
uv run ruff check && uv run ruff format --check
uv run pytest                # bakes all four templates and checks the output
uvx pre-commit install       # optional: run the repository hooks on commit
```

To look at what a change produces, bake everything and run the generated project's gates:

```bash
scripts/bake_all.sh          # ./build/sample-{service,cli,worker,library}
cd build/sample-service
uv sync --all-extras --dev
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run python scripts/clean_code_check.py && uv run bandit -c pyproject.toml -r src
```

`build/` is ignored by Git. Never edit baked output: change the template and bake again.

## How the templates are written

- The project lives in `<kind>/{{cookiecutter.project_slug}}/`. Directory and file names may contain `{{cookiecutter.package_name}}`.
- Use the variables from `cookiecutter.json` (`{{ cookiecutter.project_slug }}`, `{{ cookiecutter.package_name }}`, `{{ cookiecutter.description }}`, `{{ cookiecutter.owner }}`, `{{ cookiecutter.data_class }}`, `{{ cookiecutter.python_version }}`, `{{ cookiecutter.github_owner }}`, `{{ cookiecutter._template_version }}`).
- **Helm (`{{ }}`) and GitHub Actions (`${{ }}`) expressions must be protected.** Wrap the file in `{% raw %}` ... `{% endraw %}` and close and reopen the block around each Cookiecutter variable:

  ```text
  {% raw %}run: helm upgrade --install {% endraw %}{{ cookiecutter.project_slug }}{% raw %} deploy/helm -f values-${{ matrix.environment }}.yaml{% endraw %}
  ```

  Put `{% endraw %}` directly after the last character of the file (the trailing newline stays outside) so that the baked file ends with exactly one newline.
- Kind-specific content is resolved by **where the file lives**, not by conditionals on the kind: a file that only the service needs exists only in `service/`. Conditionals on variables (for example `data_class`) are fine.
- Free text that ends up inside quotes (`description`, `owner`) goes through `|replace('\\', '/')|replace('"', "'")`, as in the existing files. TOML, YAML, Dockerfile labels and Python string literals all depend on it, and `tests/test_bake.py` bakes hostile text to prove it.
- The generated project's quality gates (the `pyproject.toml` tool configuration, `scripts/clean_code_check.py`, pre-commit, the workflows) are the standard. Do not weaken a gate to make a sample pass; fix the sample.

### Files shared between templates

The same file in several templates must be identical, apart from the kind-specific exceptions listed in `KIND_SPECIFIC` in `tests/test_bake.py`; the test `test_shared_files_are_identical_across_templates` fails when copies drift. Edit one copy, then copy it over the others:

```bash
src='service/{{cookiecutter.project_slug}}/scripts/clean_code_check.py'
for kind in cli worker library; do cp "$src" "$kind/{{cookiecutter.project_slug}}/scripts/clean_code_check.py"; done
```

The two hooks are shared too; `post_gen_project.py` differs only in its `KIND` constant.

### Adding or changing a variable

1. Add it to **all four** `cookiecutter.json` files (same name and order; the contract test compares the key list).
2. Validate it in `hooks/pre_gen_project.py` if it can be wrong, and add the failing inputs to `test_invalid_input_fails_the_pre_gen_hook`.
3. Document it in the variable table of `README.md`.
4. A new variable needs a default, otherwise it is a major change for consumers that call the templates non-interactively (the onboarding agent does).

## Pull requests

- Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `ci:`, `chore:`), one logical change per commit.
- Add a line to `## [Unreleased]` in `CHANGELOG.md` for every change that alters generated output.
- `Templates verified` must be green. It is the required status check; it also runs weekly, so a failure on `main` without a code change means upstream drift (a new tool release, a changed action or provider). Fix the template, do not skip the check.

## Releasing

Releases are semantic version tags `vX.Y.Z`; consumers pin them (see the versioning policy in the README).

1. Decide the version: major for breaking changes to the contract (directory or variable renamed or removed, minimum Python raised), minor for backwards-compatible additions, patch for fixes.
2. Set `_template_version` to the new version in all four `cookiecutter.json` files, rename `## [Unreleased]` in `CHANGELOG.md` to `## [X.Y.Z] - YYYY-MM-DD` and add a fresh empty `## [Unreleased]`.
3. Merge to `main` once `Templates verified` is green.
4. Tag and push: `git tag -s vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z`.

The `release` workflow rejects a tag that does not match `_template_version` or has no changelog section, runs the whole verification again, and then creates the GitHub release with the changelog section and generated notes. Tags are never moved or deleted after publication; fix forward with a new patch version.

## Keeping tool versions current

The templates pin tool versions in a few places that Dependabot cannot see (the files are Jinja until baked): the `rev:` entries in each `.pre-commit-config.yaml`, the action versions in the generated workflows, and the base images in the Dockerfiles. Review them when the weekly run turns red and at least before each minor release. Keep the `ruff-pre-commit` `rev` equal to the Ruff version the generated project resolves; a mismatch makes pre-commit and CI disagree.

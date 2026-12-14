"""Bake every template with the Cookiecutter API and check what comes out.

This is the same path as ``cookiecutter <repo> --directory <kind> --no-input``: the tests do
not mock anything. The generated projects' own gates (ruff, mypy, pytest, helm, terraform, ...)
run in ``.github/workflows/verify-templates.yml``; these tests are the fast, hermetic layer.
"""

from __future__ import annotations

import ast
import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml
from cookiecutter.exceptions import FailedHookException
from cookiecutter.main import cookiecutter

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("service", "cli", "worker", "library")
TEMPLATE_DIR = "{{cookiecutter.project_slug}}"
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
UNRENDERED = re.compile(
    r"\{\{-?\s*cookiecutter|\{%-?\s*(?:raw|endraw|if|elif|else|endif|for|endfor)\b"
)

COMMON = {
    ".env.example",
    ".github/workflows/cd.yml",
    ".github/workflows/ci.yml",
    ".gitignore",
    ".gitlab-ci.yml",
    ".gitleaks.toml",
    ".pre-commit-config.yaml",
    ".template-provenance.json",
    "CODEOWNERS",
    "README.md",
    "SECURITY.md",
    "docs/STANDARDS.md",
    "pyproject.toml",
    "scripts/clean_code_check.py",
    "src/{pkg}/__init__.py",
    "src/{pkg}/config.py",
    "src/{pkg}/logging_config.py",
    "src/{pkg}/telemetry.py",
    "tests/conftest.py",
    "tests/unit/test_config.py",
    "tests/unit/test_logging.py",
}
CONTAINER = {"Dockerfile", ".dockerignore"}
HELM_WORKLOAD = {
    "deploy/helm/Chart.yaml",
    "deploy/helm/values.yaml",
    "deploy/helm/values-dev.yaml",
    "deploy/helm/values-test.yaml",
    "deploy/helm/values-prod.yaml",
    "deploy/helm/templates/_helpers.tpl",
    "deploy/helm/templates/deployment.yaml",
    "deploy/helm/templates/hpa.yaml",
    "deploy/helm/templates/networkpolicy.yaml",
    "deploy/helm/templates/serviceaccount.yaml",
}
EXTRA = {
    "service": CONTAINER
    | HELM_WORKLOAD
    | {
        "deploy/helm/templates/ingress.yaml",
        "deploy/helm/templates/pdb.yaml",
        "deploy/helm/templates/service.yaml",
        "infra/terraform/env/dev.tfvars",
        "infra/terraform/env/prod.tfvars",
        "infra/terraform/env/test.tfvars",
        "infra/terraform/main.tf",
        "infra/terraform/outputs.tf",
        "infra/terraform/providers.tf",
        "infra/terraform/variables.tf",
        "src/{pkg}/api/__init__.py",
        "src/{pkg}/api/routes.py",
        "src/{pkg}/api/schemas.py",
        "src/{pkg}/main.py",
        "tests/integration/test_smoke.py",
        "tests/unit/test_api.py",
    },
    "cli": {
        ".github/workflows/release.yml",
        "src/{pkg}/cli.py",
        "tests/unit/test_cli.py",
    },
    "worker": CONTAINER
    | HELM_WORKLOAD
    | {
        "src/{pkg}/worker.py",
        "tests/unit/test_worker.py",
    },
    "library": {
        ".github/workflows/release.yml",
        "src/{pkg}/core.py",
        "tests/unit/test_core.py",
    },
}
DEFAULT_SLUG = {
    "service": "my-service",
    "cli": "my-tool",
    "worker": "my-worker",
    "library": "my-library",
}
# Files that legitimately differ between kinds; every other path that exists in more than one
# template must be byte-identical so that shared files cannot drift apart.
KIND_SPECIFIC = {
    ".env.example",
    ".github/workflows/cd.yml",
    ".github/workflows/ci.yml",
    ".gitlab-ci.yml",
    ".pre-commit-config.yaml",
    "README.md",
    "pyproject.toml",
    "Dockerfile",
    "cookiecutter.json",
    "hooks/post_gen_project.py",
    "deploy/helm/values.yaml",
    "deploy/helm/values-dev.yaml",
    "deploy/helm/values-test.yaml",
    "deploy/helm/values-prod.yaml",
    "deploy/helm/templates/deployment.yaml",
    "deploy/helm/templates/networkpolicy.yaml",
}


def bake(kind: str, output: Path, config_dir: Path, **context: str) -> Path:
    """Bake ``kind`` into ``output`` exactly as ``cookiecutter --directory`` would."""
    config = config_dir / "cookiecutter.yaml"
    config.write_text(
        f"cookiecutters_dir: {(config_dir / 'cookiecutters').as_posix()}\n"
        f"replay_dir: {(config_dir / 'replay').as_posix()}\n",
        encoding="utf-8",
    )
    produced = cookiecutter(
        str(ROOT),
        directory=kind,
        no_input=True,
        extra_context=context or None,
        output_dir=str(output),
        config_file=str(config),
    )
    return Path(produced)


def files_of(project: Path) -> set[str]:
    """Return the project's files as sorted-independent posix paths."""
    return {p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}


def read(project: Path, relative: str) -> str:
    """Read a text file of the project."""
    return (project / relative).read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def baked(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Every template baked once with a confidential data class and an explicit name."""
    out: dict[str, Path] = {}
    for kind in KINDS:
        out[kind] = bake(
            kind,
            tmp_path_factory.mktemp(f"bake-{kind}"),
            tmp_path_factory.mktemp(f"cfg-{kind}"),
            project_name=f"Sample {kind.capitalize()}",
            data_class="confidential",
            github_owner="Sush-Shek",
        )
    return out


@pytest.fixture
def work(tmp_path: Path) -> tuple[Path, Path]:
    """An output directory and a Cookiecutter config directory, both private to the test."""
    output, config = tmp_path / "out", tmp_path / "cfg"
    output.mkdir()
    config.mkdir()
    return output, config


# --------------------------------------------------------------------------- contract


def test_every_kind_has_a_template() -> None:
    assert {p.name for p in ROOT.iterdir() if (p / "cookiecutter.json").is_file()} == set(KINDS)
    for kind in KINDS:
        assert (ROOT / kind / TEMPLATE_DIR).is_dir()
        assert (ROOT / kind / "hooks" / "pre_gen_project.py").is_file()
        assert (ROOT / kind / "hooks" / "post_gen_project.py").is_file()


@pytest.mark.parametrize("kind", KINDS)
def test_cookiecutter_json_contract(kind: str) -> None:
    config = json.loads((ROOT / kind / "cookiecutter.json").read_text(encoding="utf-8"))
    assert list(config) == [
        "project_name",
        "project_slug",
        "package_name",
        "description",
        "owner",
        "data_class",
        "python_version",
        "github_owner",
        "_template_version",
        "_copy_without_render",
    ]
    assert config["data_class"] == ["internal", "public", "confidential", "restricted"]
    assert config["python_version"] == ["3.12", "3.13"]
    assert config["owner"] == "platform-team"
    assert SEMVER.match(config["_template_version"])
    assert "project_name|lower|replace(' ', '-')|replace('_', '-')" in config["project_slug"]
    assert "project_slug|replace('-', '_')" in config["package_name"]


def test_template_versions_agree() -> None:
    versions = {
        json.loads((ROOT / k / "cookiecutter.json").read_text(encoding="utf-8"))[
            "_template_version"
        ]
        for k in KINDS
    }
    assert len(versions) == 1, f"templates disagree on _template_version: {versions}"


def test_shared_files_are_identical_across_templates() -> None:
    by_path: dict[str, dict[str, bytes]] = {}
    for kind in KINDS:
        base = ROOT / kind
        for path in base.rglob("*"):
            if path.is_file():
                relative = path.relative_to(base).as_posix().replace(TEMPLATE_DIR + "/", "")
                by_path.setdefault(relative, {})[kind] = path.read_bytes()
    drifted = [
        f"{relative} differs between {sorted(copies)}"
        for relative, copies in sorted(by_path.items())
        if relative not in KIND_SPECIFIC and len(set(copies.values())) > 1
    ]
    assert not drifted, "\n".join(drifted)


def test_post_gen_hooks_differ_only_in_the_kind() -> None:
    normalised = {
        kind: (ROOT / kind / "hooks" / "post_gen_project.py")
        .read_text(encoding="utf-8")
        .replace(f'KIND = "{kind}"', 'KIND = "<kind>"')
        for kind in KINDS
    }
    assert len(set(normalised.values())) == 1


# --------------------------------------------------------------------------- baked output


@pytest.mark.parametrize("kind", KINDS)
def test_expected_files(kind: str, baked: dict[str, Path]) -> None:
    pkg = f"sample_{kind}"
    expected = {p.format(pkg=pkg) for p in COMMON | EXTRA[kind]}
    actual = files_of(baked[kind])
    assert baked[kind].name == f"sample-{kind}"
    assert actual - expected == set(), "unexpected files"
    assert expected - actual == set(), "missing files"


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_is_left_unrendered(kind: str, baked: dict[str, Path]) -> None:
    offenders = [
        f"{path}: {UNRENDERED.search(read(baked[kind], path)).group(0)!r}"  # type: ignore[union-attr]
        for path in sorted(files_of(baked[kind]))
        if UNRENDERED.search(read(baked[kind], path))
    ]
    assert not offenders, "\n".join(offenders)


@pytest.mark.parametrize("kind", KINDS)
def test_pyproject_parses(kind: str, baked: dict[str, Path]) -> None:
    data = tomllib.loads(read(baked[kind], "pyproject.toml"))
    assert data["project"]["name"] == f"sample-{kind}"
    assert data["project"]["requires-python"] == ">=3.12"
    assert data["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] == [f"src/sample_{kind}"]
    assert data["tool"]["mypy"]["packages"] == [f"sample_{kind}"]
    assert ("scripts" in data["project"]) == (kind == "cli")
    for name in (".gitleaks.toml",):
        tomllib.loads(read(baked[kind], name))


@pytest.mark.parametrize("kind", KINDS)
def test_python_files_compile(kind: str, baked: dict[str, Path]) -> None:
    for relative in sorted(files_of(baked[kind])):
        if relative.endswith(".py"):
            compile(read(baked[kind], relative), relative, "exec")


@pytest.mark.parametrize("kind", KINDS)
def test_yaml_files_parse(kind: str, baked: dict[str, Path]) -> None:
    for relative in sorted(files_of(baked[kind])):
        if relative.endswith((".yml", ".yaml")) and "/templates/" not in relative:
            list(yaml.safe_load_all(read(baked[kind], relative)))


@pytest.mark.parametrize("kind", KINDS)
def test_provenance(kind: str, baked: dict[str, Path]) -> None:
    record = json.loads(read(baked[kind], ".template-provenance.json"))
    assert record["template"] == "cookiecutter-python"
    assert record["kind"] == kind
    assert record["repository"] == "https://github.com/Sush-Shek/cookiecutter-python"
    assert SEMVER.match(record["version"])
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", record["generated_at"])
    assert record["source"] == "local"
    context = record["context"]
    assert context["project_slug"] == f"sample-{kind}"
    assert context["data_class"] == "confidential"
    assert context["github_owner"] == "Sush-Shek"
    assert context["_template_version"] == record["version"]
    leaked = {"_output_dir", "_repo_dir", "_checkout", "_template", "_copy_without_render"}
    assert not leaked & set(context), "machine-specific keys must not be recorded"


def test_provenance_timestamp_honours_source_date_epoch(
    work: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    project = bake("library", *work)
    record = json.loads(read(project, ".template-provenance.json"))
    assert record["generated_at"] == "1970-01-01T00:00:00Z"


@pytest.mark.parametrize("kind", KINDS)
def test_defaults_bake_without_any_input(kind: str, work: tuple[Path, Path]) -> None:
    project = bake(kind, *work)
    slug = DEFAULT_SLUG[kind]
    assert project.name == slug
    context = json.loads(read(project, ".template-provenance.json"))["context"]
    assert context["package_name"] == slug.replace("-", "_")
    assert context["owner"] == "platform-team"
    assert context["data_class"] == "internal"
    assert context["python_version"] == "3.12"


@pytest.mark.parametrize("kind", ["service", "worker"])
def test_go_templates_and_actions_expressions_survive(kind: str, baked: dict[str, Path]) -> None:
    deployment = read(baked[kind], "deploy/helm/templates/deployment.yaml")
    assert '{{ include "app.name" . }}' in deployment
    assert "{{- range $k, $v := .Values.env }}" in deployment
    assert "${{ github.ref }}" in read(baked[kind], ".github/workflows/cd.yml")
    assert f"deploy/helm -n sample-{kind}" in read(baked[kind], ".github/workflows/cd.yml")


def test_codeowners_uses_github_owner(baked: dict[str, Path]) -> None:
    assert read(baked["service"], "CODEOWNERS").strip() == "* @Sush-Shek"


def test_cli_exposes_the_script(baked: dict[str, Path]) -> None:
    data = tomllib.loads(read(baked["cli"], "pyproject.toml"))
    assert data["project"]["scripts"] == {"sample-cli": "sample_cli.cli:main"}


# --------------------------------------------------------------------------- variables


@pytest.mark.parametrize(
    ("data_class", "private"),
    [("internal", False), ("public", False), ("confidential", True), ("restricted", True)],
)
def test_data_class_drives_network_exposure(
    data_class: str, private: bool, work: tuple[Path, Path]
) -> None:
    project = bake("service", *work, data_class=data_class)
    terraform = read(project, "infra/terraform/main.tf")
    assert f"public_network_access_enabled = {str(not private).lower()}" in terraform
    assert (f'data-class  = "{data_class}"') in terraform
    assert ("#checkov:skip=CKV_AZURE_189" in terraform) is (not private)
    assert f"**{data_class}**" in read(project, "README.md")


@pytest.mark.parametrize("kind", KINDS)
def test_python_version_choice_is_applied(kind: str, work: tuple[Path, Path]) -> None:
    project = bake(kind, *work, python_version="3.13")
    data = tomllib.loads(read(project, "pyproject.toml"))
    assert data["project"]["requires-python"] == ">=3.13"
    assert data["tool"]["ruff"]["target-version"] == "py313"
    assert data["tool"]["mypy"]["python_version"] == "3.13"
    assert "python3.13" in read(project, ".gitlab-ci.yml")
    assert "uv python install 3.13" in read(project, ".github/workflows/ci.yml")
    if kind in {"service", "worker"}:
        dockerfile = read(project, "Dockerfile")
        assert "-python3.13-bookworm-slim AS builder" in dockerfile
        assert "FROM python:3.13-slim-bookworm AS runtime" in dockerfile


@pytest.mark.parametrize("kind", KINDS)
def test_free_text_cannot_break_the_generated_files(kind: str, work: tuple[Path, Path]) -> None:
    description = 'Say "hi": it\'s a [test] {x} #1 \\ done'
    owner = 'Team "A" \\ B'
    project = bake(kind, *work, description=description, owner=owner)
    safe_description = "Say 'hi': it's a [test] {x} #1 / done"
    data = tomllib.loads(read(project, "pyproject.toml"))
    assert data["project"]["description"] == safe_description
    assert data["project"]["authors"] == [{"name": "Team 'A' / B"}]
    for relative in files_of(project):
        if relative.endswith(".py"):
            ast.parse(read(project, relative), relative)
        elif relative.endswith((".yml", ".yaml")) and "/templates/" not in relative:
            list(yaml.safe_load_all(read(project, relative)))
    if kind in {"service", "worker"}:
        chart = yaml.safe_load(read(project, "deploy/helm/Chart.yaml"))
        assert chart["description"] == safe_description
        assert f'description="{safe_description}"' in read(project, "Dockerfile")
    # the README is prose, so the text is kept as typed
    assert description in read(project, "README.md")


# --------------------------------------------------------------------------- pre-gen hook


@pytest.mark.parametrize(
    ("context", "message"),
    [
        ({"project_slug": "Bad_Slug"}, "project_slug"),
        ({"project_slug": "1abc"}, "project_slug"),
        ({"project_slug": "a--b"}, "project_slug"),
        ({"project_slug": "-a"}, "project_slug"),
        ({"project_slug": "a-"}, "project_slug"),
        ({"project_slug": "has space"}, "project_slug"),
        ({"project_slug": "ok-slug", "package_name": "class"}, "package_name"),
        ({"project_slug": "ok-slug", "package_name": "9pkg"}, "package_name"),
        ({"project_slug": "ok-slug", "package_name": "pkg-name"}, "package_name"),
        ({"github_owner": "bad owner!"}, "github_owner"),
        ({"github_owner": "-leading-hyphen"}, "github_owner"),
        ({"description": "two\nlines"}, "description"),
        ({"owner": ""}, "owner"),
    ],
)
@pytest.mark.parametrize("kind", ["service", "library"])
def test_invalid_input_fails_the_pre_gen_hook(
    kind: str,
    context: dict[str, str],
    message: str,
    work: tuple[Path, Path],
    capfd: pytest.CaptureFixture[str],
) -> None:
    output, config = work
    with pytest.raises(FailedHookException):
        bake(kind, output, config, **context)
    assert message in capfd.readouterr().err
    assert list(output.iterdir()) == [], "a failed validation must not write anything"


def test_project_name_that_slugifies_badly_is_rejected(work: tuple[Path, Path]) -> None:
    with pytest.raises(FailedHookException):
        bake("cli", *work, project_name="My Tool!")


@pytest.mark.parametrize("owner", ["Sush-Shek", "my-org/platform-team", "a"])
def test_valid_github_owner_forms_are_accepted(owner: str, work: tuple[Path, Path]) -> None:
    project = bake("library", *work, github_owner=owner)
    assert read(project, "CODEOWNERS").strip() == f"* @{owner}"

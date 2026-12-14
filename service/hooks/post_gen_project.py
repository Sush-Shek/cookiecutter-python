"""Record where the project came from and print the next steps.

Runs inside the freshly generated project directory.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

TEMPLATE = "cookiecutter-python"
KIND = "service"
REPOSITORY = "https://github.com/Sush-Shek/cookiecutter-python"
PROVENANCE_FILE = ".template-provenance.json"

CONTEXT = json.loads(r"""{{ cookiecutter | jsonify }}""")

# Cookiecutter adds machine-specific private keys to the context; none of them belong in the record.
_SECRET_HINT = re.compile(
    r"secret|token|password|passwd|credential|api[_-]?key|private[_-]?key", re.I
)
_URL_USERINFO = re.compile(r"(?<=//)[^/@\s]+@")


def _source(template: str) -> str:
    """Where the template was fetched from; local paths are reduced to ``local``."""
    if "://" in template or template.startswith(("gh:", "gl:", "bb:", "git@")):
        return _URL_USERINFO.sub("", template)
    return "local"


def _generated_at() -> str:
    """UTC timestamp; honours SOURCE_DATE_EPOCH so that builds can be reproduced."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    moment = (
        datetime.fromtimestamp(int(epoch), tz=timezone.utc)
        if epoch
        else datetime.now(tz=timezone.utc)
    )
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_record(context: dict[str, str]) -> dict[str, object]:
    """Return the provenance record for ``context``."""
    public = {
        key: value
        for key, value in context.items()
        if (not key.startswith("_") or key == "_template_version") and not _SECRET_HINT.search(key)
    }
    return {
        "schema": 1,
        "template": TEMPLATE,
        "kind": KIND,
        "version": context["_template_version"],
        "repository": REPOSITORY,
        "source": _source(str(context.get("_template", ""))),
        "context": public,
        "generated_at": _generated_at(),
    }


def main() -> None:
    """Write the provenance file and print how to continue."""
    record = build_record(CONTEXT)
    Path(PROVENANCE_FILE).write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    slug = CONTEXT["project_slug"]
    print(f"Created {slug} from the {KIND} template v{CONTEXT['_template_version']}.")
    print("Next steps:")
    print(f"  cd {slug}")
    print("  git init -b main")
    print("  uv sync --all-extras --dev")
    print("  uv run pre-commit install")
    print("  uv run pytest")
    print("  uv run python scripts/clean_code_check.py")
    print("Review CODEOWNERS, docs/STANDARDS.md and SECURITY.md before the first release.")


if __name__ == "__main__":
    main()

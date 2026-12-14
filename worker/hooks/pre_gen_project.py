"""Validate the Cookiecutter context before anything is written.

Runs before generation. Prints every problem and exits with status 1 so that a bad
name never produces a half-written project.
"""

from __future__ import annotations

import json
import keyword
import re
import sys

CONTEXT = json.loads(r"""{{ cookiecutter | jsonify }}""")

SLUG_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
GITHUB_OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:/[A-Za-z0-9._-]{1,100})?$")
MAX_TEXT = 500


def _single_line(label: str, value: str) -> list[str]:
    problems = []
    if not value.strip():
        problems.append(f"{label} must not be empty")
    if len(value) > MAX_TEXT:
        problems.append(f"{label} must be at most {MAX_TEXT} characters")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        problems.append(f"{label} must be a single line without control characters")
    return problems


def validate(context: dict[str, str]) -> list[str]:
    """Return one message per invalid value in ``context``."""
    problems: list[str] = []
    slug = context["project_slug"]
    if not SLUG_RE.fullmatch(slug):
        problems.append(
            f"project_slug {slug!r} is invalid: use lowercase letters, digits and single hyphens, "
            "starting with a letter (pattern ^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$)"
        )
    package = context["package_name"]
    if not (package.isascii() and package.isidentifier()) or keyword.iskeyword(package):
        problems.append(
            f"package_name {package!r} is not a valid Python package name: it must be an ASCII "
            "identifier and not a reserved word"
        )
    if not GITHUB_OWNER_RE.fullmatch(context["github_owner"]):
        problems.append(
            f"github_owner {context['github_owner']!r} is invalid: use a GitHub user, "
            "organisation or organisation/team name"
        )
    problems += _single_line("description", context["description"])
    problems += _single_line("owner", context["owner"])
    return problems


def main() -> int:
    """Validate the rendered context."""
    problems = validate(CONTEXT)
    for problem in problems:
        print(f"ERROR: {problem}", file=sys.stderr)
    if problems:
        print("ERROR: nothing was generated. Fix the values above and run again.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env bash
# Bake all four templates into ./build for local inspection.
#   scripts/bake_all.sh [output-dir]      (default: build)
# Needs uv (https://docs.astral.sh/uv/). Each project lands in <output-dir>/sample-<kind>.
set -euo pipefail

cd "$(dirname "$0")/.."
out="${1:-build}"
rm -rf "$out"
mkdir -p "$out"

for kind in service cli worker library; do
  title="$(printf '%s' "${kind:0:1}" | tr '[:lower:]' '[:upper:]')${kind:1}"
  echo "==> baking ${kind}"
  uvx --from "cookiecutter>=2.6" cookiecutter . --directory "$kind" --no-input \
    project_name="Sample ${title}" data_class=confidential github_owner=Sush-Shek -o "$out" >/dev/null
  echo "    $(find "$out/sample-${kind}" -type f | wc -l | tr -d ' ') files in ${out}/sample-${kind}"
done
echo "done: inspect ${out}/"

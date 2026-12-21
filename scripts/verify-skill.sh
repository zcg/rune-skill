#!/usr/bin/env bash
# Verify the rune skill against a Rune source tree: API names, example paths, generated indexes.
# Usage: bash verify-skill.sh [RUNE_ROOT]
# RUNE_ROOT resolution: argument -> $RUNE_ROOT -> local-repo.txt -> cwd/ancestors ->
#   $CARGO_HOME/git/checkouts/rune-* -> $CARGO_HOME/registry/src/*/rune-ui-*
set -uo pipefail
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
status=0
ROOT="$(python3 "$SKILL_DIR/scripts/check-api-names.py" --print-root "${1:-}")" || {
  echo "Cannot verify: no Rune source tree found (see message above)." >&2
  exit 2
}
echo "== rune source: $ROOT @ $(git -C "$ROOT" log -1 --format='%h %ci' 2>/dev/null || echo 'not a git checkout') =="
echo "== 1/3 skill API names + example paths =="
python3 "$SKILL_DIR/scripts/check-api-names.py" "$ROOT" || status=1
if [ -f "$ROOT/scripts/gen-api-index.py" ]; then
  echo "== 2/3 docs/api-index.md in sync with source =="
  python3 "$ROOT/scripts/gen-api-index.py" --repo "$ROOT" --check || status=1
  echo "== 3/3 docs/kit-api-index.md in sync with source =="
  python3 "$ROOT/scripts/gen-api-index.py" --repo "$ROOT" --kit --check || status=1
else
  echo "== 2-3/3 generated indexes skipped (not a full checkout: $ROOT) =="
fi
if [ "$status" -eq 0 ]; then echo "skill verification OK"; else echo "skill verification found issues (see above)"; fi
exit "$status"

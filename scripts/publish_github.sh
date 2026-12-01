#!/usr/bin/env bash
# One-shot publish: create the GitHub repo, push main, enable Pages.
#
# Prereq (once):  ~/.local/bin/gh auth login
# or:            export GH_TOKEN=<pat with repo + workflow scopes>
#
# Then:          bash scripts/publish_github.sh [repo-name]
set -euo pipefail

REPO_NAME="${1:-guru-pashupati-archive}"
GH="$HOME/.local/bin/gh"
[ -x "$GH" ] || GH="$(command -v gh || true)"
[ -n "$GH" ] || { echo "gh CLI not found. Install it or set GH_TOKEN and use the manual commands in README.md"; exit 1; }

cd "$(dirname "$0")/.."

if ! "$GH" auth status >/dev/null 2>&1; then
  echo "Not authenticated. Run:  $GH auth login"
  exit 1
fi

OWNER="$("$GH" api user --jq .login)"
echo "Publishing as: $OWNER/$REPO_NAME"

if git remote get-url origin >/dev/null 2>&1; then
  echo "Remote 'origin' already exists: $(git remote get-url origin)"
  git push -u origin main
else
  "$GH" repo create "$REPO_NAME" --public --source=. --remote=origin --push \
    --description "Categorized, searchable archive of Guru Pashupati's YouTube teachings"
fi

# Enable GitHub Pages with the Actions build type (idempotent).
"$GH" api -X POST "repos/$OWNER/$REPO_NAME/pages" -f build_type=workflow >/dev/null 2>&1 \
  && echo "Pages enabled (GitHub Actions source)" \
  || echo "Pages already enabled or requires the web UI: Settings -> Pages -> Source: GitHub Actions"

echo
echo "Repo:    https://github.com/$OWNER/$REPO_NAME"
echo "Actions: https://github.com/$OWNER/$REPO_NAME/actions"
echo "Site:    https://$OWNER.github.io/$REPO_NAME/   (first deploy takes ~1 min)"

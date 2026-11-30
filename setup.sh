#!/usr/bin/env bash
# One-time setup: public GitHub repo, Pages via Actions, venv, then start the loop in tmux.
set -euo pipefail
cd "$(dirname "$0")"
REPO="${1:-politeia}"

for t in git gh python3 node npm tmux claude sha256sum; do
  command -v "$t" >/dev/null || { echo "missing: $t"; exit 1; }
done
gh auth status >/dev/null 2>&1 || { echo "gh is not logged in: run 'gh auth login' then rerun ./setup.sh"; exit 1; }

chmod +x loop.sh gates/gates.py
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip pytest

if [ ! -d .git ]; then
  git init -q -b main
  git add -A
  git commit -qm "Politeia scaffold: loop, gates, milestones"
fi

if ! git remote get-url origin >/dev/null 2>&1; then
  gh repo create "$REPO" --public --source . --push \
    --description "Political philosophy test that matches you to philosophers (species) and traditions (genera)"
else
  git push -u origin main
fi

OWNER_REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
gh api -X POST "repos/$OWNER_REPO/pages" -f build_type=workflow >/dev/null 2>&1 \
  || gh api -X PUT "repos/$OWNER_REPO/pages" -f build_type=workflow >/dev/null 2>&1 || true
gh workflow run pages.yml >/dev/null 2>&1 || true

rm -f "$HOME/.politeia-lock"   # loop re-pins protected file hashes on first run
echo "Repo: https://github.com/$OWNER_REPO"
echo "Pages: $(gh api "repos/$OWNER_REPO/pages" -q .html_url 2>/dev/null || echo 'pending')"

if tmux has-session -t politeia 2>/dev/null; then
  echo "tmux session 'politeia' already exists"
else
  tmux new-session -d -s politeia "./loop.sh 2>&1 | tee -a logs/loop.out"
  echo "Loop started: tmux attach -t politeia"
fi

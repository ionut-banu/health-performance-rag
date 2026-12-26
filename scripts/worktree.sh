#!/usr/bin/env bash
# Create an isolated worktree for one issue, with the gitignored state it needs.
# Usage: scripts/worktree.sh <issue-number> <slug>    (see _docs/process.md)
set -euo pipefail

if [ $# -ne 2 ]; then
  echo "usage: $0 <issue-number> <slug>" >&2
  exit 2
fi
n=$1
slug=$2

# The main checkout, even when run from inside another worktree.
main=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
dir="$(dirname "$main")/$(basename "$main")-issue-$n"
branch="issue-$n-$slug"

if [ -e "$dir" ]; then
  echo "$dir already exists" >&2
  exit 1
fi
if git -C "$main" show-ref --verify --quiet "refs/heads/$branch"; then
  echo "branch $branch already exists" >&2
  exit 1
fi

git -C "$main" worktree add "$dir" -b "$branch" >&2

# Shared read-only by convention: an issue that rebuilds an index replaces the
# link with a real copy first, never writes through it. data/feedback.db is
# deliberately not linked, so runs here never touch real usage data.
link() {
  if [ -e "$main/$1" ]; then
    ln -s "$main/$1" "$dir/$1"
  else
    echo "warning: $1 not found in $main, not linked" >&2
  fi
}
mkdir -p "$dir/data"
link .env
# Copied, not linked: build_documents.py overwrites this file in place, which
# through a link would change the main checkout's knowledge base.
if [ -e "$main/data/documents.jsonl" ]; then
  cp "$main/data/documents.jsonl" "$dir/data/documents.jsonl"
else
  echo "warning: data/documents.jsonl not found in $main, not copied" >&2
fi
for f in "$main"/data/vector_index_*.db "$main"/data/all_*_episodes.json; do
  [ -e "$f" ] && link "data/$(basename "$f")"
done
link data/raw_transcripts

echo "$dir"

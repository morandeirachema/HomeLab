#!/usr/bin/env bash
# Copy wiki/*.md into the GitHub wiki repo and push it.
# Requires: Wiki enabled on the repo (Settings > Features > Wiki), and at least one page
# created once in the web UI so the wiki git repo exists. Run from the repo root.
set -euo pipefail

REPO="${REPO:-morandeirachema/ProxmoxCluster}"
SRC="$(cd "$(dirname "$0")/.." && pwd)/wiki"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

git clone -q "https://github.com/${REPO}.wiki.git" "$TMP/wiki" || {
  echo "Wiki repo not found. Enable Wiki in the repo settings and create one page in the web UI first."
  exit 1
}

cp "$SRC"/*.md "$TMP/wiki/"
cd "$TMP/wiki"
git add -A
if git diff --cached --quiet; then
  echo "Wiki already up to date."
  exit 0
fi
git commit -q -m "Sync wiki from repo wiki/ folder"
git push -q origin HEAD
echo "Wiki published: https://github.com/${REPO}/wiki"

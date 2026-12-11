#!/usr/bin/env bash
# Idempotent setup for the Mac mini. Run from the repo root: ./mac-mini/bootstrap.sh
# Steps that download software or models ask for confirmation first.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
PLIST_SRC="$REPO/mac-mini/launchd/com.lab.ollama.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.lab.ollama.plist"

confirm() {
  read -r -p "$1 [y/N] " answer
  [[ "$answer" =~ ^[Yy]$ ]]
}

if ! command -v brew >/dev/null; then
  echo "Homebrew is required. Install it from https://brew.sh first."
  exit 1
fi

echo "== Brewfile =="
if confirm "Install the packages in mac-mini/Brewfile (downloads software)?"; then
  brew bundle --file="$REPO/mac-mini/Brewfile"
fi

echo "== Ollama launch agent =="
mkdir -p "$HOME/Library/LaunchAgents"
cp "$PLIST_SRC" "$PLIST_DST"
launchctl bootout "gui/$(id -u)/com.lab.ollama" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"
echo "Ollama agent loaded on 127.0.0.1:11434 (localhost only)."

echo "== Models =="
if confirm "Pull the models listed in mac-mini/models.txt (several GB, downloads)?"; then
  while read -r model _; do
    [[ -z "$model" || "$model" == \#* ]] && continue
    ollama pull "$model"
  done < "$REPO/mac-mini/models.txt"
fi

echo "== Vault =="
echo "Open Obsidian and choose 'Open folder as vault' → $REPO/vault"
echo "Done."

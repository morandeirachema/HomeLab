#!/usr/bin/env bash
# Create or update the second brain's notes folder: make brain-vault (NOTES=~/Notes by default).
#
# Linked from this checkout, so a git pull in HomeLab updates them: the engine (brain, _brain/), the
# rulebook (AGENTS.md, CLAUDE.md) and the agents' entry points (.claude/commands, .agents/).
# Copied once from seed/, then the vault's own: Templates/, .obsidian/, Home.md, .gitignore, a first note.
# The notes folder is its own git repository with no remote: notes stay on this Mac and its backups.
# Safe to run again: it never overwrites a note or a file you changed. One exception: a .gitignore that
# lacks the rules keeping 99-Private/ and .brain/ out of git gets them added at its end.
set -euo pipefail

kit="$(cd "$(dirname "$0")" && pwd -P)"
vault="${1:?usage: link-vault.sh <notes folder>}"
mkdir -p "$vault"
vault="$(cd "$vault" && pwd -P)" # the real path: a symlink into the checkout must not pass the check below
repo="$(dirname "$kit")"

case "$vault/" in
  "$repo/"*) echo "error: $vault is inside the HomeLab checkout; notes must live outside it" >&2; exit 1 ;;
esac

for d in 00-Inbox 01-Daily/Weekly 02-Projects 03-Areas 04-Resources 05-Notes 06-Archive 99-Private Attachments .claude .agents; do
  mkdir -p "$vault/$d"
done

status=0
link() { # link <path in the kit and in the vault>
  local src="$kit/$1" dst="$vault/$1"
  if [[ -L "$dst" || ! -e "$dst" ]]; then
    ln -sfn "$src" "$dst"
    echo "link  $1 -> $src"
  else
    echo "skip  $1: a real file or folder is there; move it away and run again" >&2
    status=1
  fi
}
for p in brain _brain AGENTS.md CLAUDE.md .claude/commands .agents/rules .agents/skills; do
  link "$p"
done

while IFS= read -r f; do
  f="${f#./}"
  if [[ ! -e "$vault/$f" ]]; then
    mkdir -p "$(dirname "$vault/$f")"
    cp -p "$kit/seed/$f" "$vault/$f"
    echo "seed  $f"
  fi
done < <(cd "$kit/seed" && find . -type f ! -name .DS_Store)

if [[ ! -d "$vault/.git" ]]; then
  git -C "$vault" init -q -b main
  echo "git   init, no remote: notes stay on this Mac"
fi
# The seed's .gitignore keeps private notes and the index (.brain/, which holds their text) out of git, but a
# notes folder that already had a .gitignore never got it. Add what is missing; say so if git already tracks them.
missing=()
git -C "$vault" check-ignore -q -- 99-Private/probe.md || missing+=("99-Private/*" "!99-Private/.gitkeep")
git -C "$vault" check-ignore -q -- .brain/probe || missing+=(".brain/")
if (( ${#missing[@]} )); then
  { printf '\n# Never in git: private notes and the index (added by make brain-vault)\n'
    printf '%s\n' "${missing[@]}"; } >> "$vault/.gitignore"
  echo "fix   .gitignore: added ${missing[*]}"
fi
tracked="$(git -C "$vault" ls-files -- 99-Private .brain | grep -vx '99-Private/.gitkeep' || true)"
if [[ -n "$tracked" ]]; then
  echo "warn  git already tracks $(grep -c . <<<"$tracked") file(s) in 99-Private/ or .brain/. Untrack them:" >&2
  echo "      git -C \"$vault\" rm -r --cached --quiet --ignore-unmatch -- 99-Private .brain   (older commits and backups keep them)" >&2
  status=1
fi

remotes="$(git -C "$vault" remote)"
if [[ -n "$remotes" ]]; then
  echo "note  this notes folder has a git remote ($remotes): the brain pushes every note outside 99-Private/ there" >&2
fi

echo "done  $vault (open it in Obsidian; run ./brain status there)"
exit "$status"

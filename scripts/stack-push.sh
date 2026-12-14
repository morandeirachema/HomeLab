#!/usr/bin/env bash
# Push labs/devops/monitoring-stack to the forge, as the root of the repository make devops
# created for it. That repository's workflow then deploys the stack into k3s
# (docs/DevOps-lab.md, "Deploy from CI").
#
#   scripts/stack-push.sh
#
# Only commits travel: git subtree rewrites the history of labs/devops/monitoring-stack into
# one of its own and pushes that to the forge's main branch. git asks for the
# forge login (the first admin's) unless a credential helper already has it.
#
# Environment (optional):
#   FORGE_REPO_URL   default http://<forgejo host>:<port>/<admin>/<repository>.git, with the
#                    address from ansible/inventory.yml and the rest from
#                    ansible/roles/forgejo/defaults/main.yml
#
# Needs git with its subtree command. Runs with macOS's bash 3.2.
set -euo pipefail

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
log() { printf '==> %s\n' "$*"; }

PREFIX=labs/devops/monitoring-stack
REPO_ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEFAULTS="$REPO_ROOT/ansible/roles/forgejo/defaults/main.yml"

command -v git >/dev/null || die "missing command: git"
[[ -x "$(git --exec-path)/git-subtree" ]] || die "this git has no subtree command"

# A top-level "key: value" line of the forgejo role's defaults.
role_default() {
  local value
  value=$(awk -v key="$1:" '$1 == key { print $2; exit }' "$DEFAULTS")
  [[ -n $value ]] || die "no $1 in ansible/roles/forgejo/defaults/main.yml: set FORGE_REPO_URL"
  printf '%s\n' "$value"
}

if [[ -z ${FORGE_REPO_URL:-} ]]; then
  # The first ansible_host after the forgejo group's key.
  host=$(awk '/^[[:space:]]+forgejo:/ { p = 1 } p && /ansible_host:/ { sub(/.*ansible_host:[[:space:]]*/, ""); sub(/[[:space:]}].*/, ""); print; exit }' \
           "$REPO_ROOT/ansible/inventory.yml")
  [[ -n $host ]] || die "no forgejo host in ansible/inventory.yml: set FORGE_REPO_URL"
  port=$(role_default forgejo_http_port)
  owner=$(role_default forgejo_admin_user)
  repo=$(role_default forgejo_ci_repo)
  FORGE_REPO_URL="http://$host:$port/$owner/$repo.git"
fi

cd "$REPO_ROOT"
[[ -d $PREFIX ]] || die "no $PREFIX in this repository"
if [[ -n $(git status --porcelain -- "$PREFIX") ]]; then
  die "$PREFIX has uncommitted changes: commit them first, only commits are pushed"
fi

log "pushing $PREFIX to $FORGE_REPO_URL (main)"
git subtree push --prefix="$PREFIX" "$FORGE_REPO_URL" main
log "pushed: the workflow's run is under Actions in the forge's repository"

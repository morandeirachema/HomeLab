#!/usr/bin/env bash
# Swap the platform's third k3s server for the WALLIX PAM lab, and back.
#
#   scripts/pam-lab.sh start    stop the other labs, drain and stop k3s-3, start the PAM lab
#   scripts/pam-lab.sh stop     stop the PAM lab, start k3s-3, wait for it, uncordon it
#   scripts/pam-lab.sh status   the PAM lab's guests, k3s-3's VM and node
#
# Why: the PAM lab's four 4 GB appliances fit only with k3s-3's 6 GB free
# (docs/Labs.md, "Two labs, one at a time"). etcd keeps quorum on k3s-1 and k3s-2, but
# with no spare: losing one more node stops the API until k3s-3 is back. Pods whose
# local-path volume is on k3s-3 stay Pending meanwhile.
#
# Alerts: once k3s-3 is drained, start silences what its absence sets off (its VM, node,
# etcd member and scrape targets) for 24 hours, through amtool inside the Alertmanager pod;
# stop expires those silences. TargetDown and etcdMembersDown carry no node label, so those
# two are silenced for the whole cluster. Other alerts still reach Telegram. Alertmanager
# keeps silences in its pod only (one replica, no volume): if it restarts during the lab,
# k3s-3's alerts come back until you silence them again in the Alertmanager UI.
#
# Needs kubectl, with KUBECONFIG pointing at the platform cluster (the API VIP), not the
# DevOps lab's devops-kubeconfig, plus what scripts/lab-ctl.sh needs (curl, jq, the
# Proxmox token). Runs with macOS's bash 3.2.
set -euo pipefail

die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
log()  { printf '==> %s\n' "$*"; }
usage() { sed -n '2,/^set /s/^# \{0,1\}//p' "$0"; exit 1; }

CMD=${1:-}
case $CMD in start|stop|status) ;; *) usage ;; esac

REPO_ROOT=$(cd "$(dirname "$0")/.." && pwd)
LAB_CTL="$REPO_ROOT/scripts/lab-ctl.sh"
export LAB_CTL_SWAP=1        # lets lab-ctl reach the pam and k3s-3 tags
NODE=k3s-3                  # the k3s VM's name, Proxmox tag and Kubernetes node name
PEERS="k3s-1 k3s-2"         # must stay up: etcd's quorum while k3s-3 is off
NODE_ID=qemu/203            # k3s-3's VMID (tofu/variables.tf), as the PVE exporter labels it
NODE_IP=10.10.20.23
AM_POD=alertmanager-kube-prometheus-stack-alertmanager-0
SILENCE_BY=pam-lab.sh
for c in kubectl jq; do command -v "$c" >/dev/null || die "missing command: $c"; done

# The lab names in config/labs.yml (the keys under labs:).
other_labs() {
  awk '/^labs:/ { p = 1; next } p && /^[^ #]/ { p = 0 } p && /^  [a-z0-9_-]+:/ { sub(/^  /, ""); sub(/:.*/, ""); print }' \
    "$REPO_ROOT/config/labs.yml"
}

# lab-ctl, where a lab with no guests built is not an error.
lab_ctl() {
  local out
  if ! out=$("$LAB_CTL" "$@" 2>&1); then
    if grep -q "no guests tagged" <<<"$out"; then log "$1: no guests"; return 0; fi
    printf '%s\n' "$out" >&2
    return 1
  fi
  printf '%s\n' "$out"
}

amtool() {
  kubectl -n monitoring exec "$AM_POD" -c alertmanager -- amtool --alertmanager.url=http://127.0.0.1:9093 "$@"
}

# The drain may have moved the Alertmanager pod (it holds the silences), so wait for it.
am_ready() {
  local _
  for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do
    kubectl -n monitoring wait --for=condition=Ready "pod/$AM_POD" --timeout=15s >/dev/null 2>&1 && return 0
    sleep 5
  done
  return 1
}

silence_on() {
  local m failed=0
  am_ready || { warn "$AM_POD isn't Ready: nothing silenced, Telegram will get $NODE's alerts"; return 0; }
  # Quoted values, and [.] rather than \. so the regex parses in amtool's UTF-8 matcher mode too.
  for m in "id=\"$NODE_ID\"" "node=\"$NODE\"" "instance=~\"${NODE_IP//./[.]}(:.*)?\"" \
           'alertname="etcdMembersDown"' 'alertname="TargetDown"'; do
    amtool silence add --author="$SILENCE_BY" --duration=24h \
      --comment="$NODE is stopped for the PAM lab (make pam CMD=stop ends this)" "$m" >/dev/null \
      || { warn "could not silence $m: Telegram will get those alerts"; failed=1; }
  done
  [[ $failed == 1 ]] || log "silenced $NODE's alerts for 24 h"
}

silence_off() {
  local ids id
  ids=$(amtool silence query -o json 2>/dev/null | jq -r --arg by "$SILENCE_BY" '.[] | select(.createdBy == $by) | .id') \
    || { warn "could not read the silences: expire the $SILENCE_BY ones in Alertmanager by hand"; return 0; }
  for id in $ids; do amtool silence expire "$id" || warn "could not expire silence $id"; done
  [[ -z $ids ]] || log "expired the PAM lab's silences"
}

node_ready() {
  [[ $(kubectl get node "$1" -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}' 2>/dev/null) == True ]]
}

case $CMD in
  status)
    lab_ctl pam status
    "$LAB_CTL" "$NODE" status
    kubectl get node "$NODE" || true
    ;;

  start)
    # Fails with "no guests tagged 'pam'" before anything stops if the lab isn't built.
    "$LAB_CTL" pam status >/dev/null
    for peer in $PEERS; do
      node_ready "$peer" || die "$peer is not Ready (or KUBECONFIG isn't the platform's: now ${KUBECONFIG:-~/.kube/config}): stopping $NODE now would leave etcd without quorum"
    done
    for lab in $(other_labs); do
      log "stop the $lab lab"
      lab_ctl "$lab" stop || die "could not stop the $lab lab; the PAM lab would not fit"
    done
    log "drain $NODE"
    # A pod that can't be evicted (a PodDisruptionBudget, such as a CloudNativePG primary's)
    # stops the drain here, before anything is shut down.
    kubectl drain "$NODE" --ignore-daemonsets --delete-emptydir-data --timeout=300s \
      || die "the drain didn't finish; $NODE stays cordoned. Move what blocks it (kubectl get pdb -A), then run again, or 'kubectl uncordon $NODE' to give up"
    silence_on
    "$LAB_CTL" "$NODE" stop
    "$LAB_CTL" pam start
    log "the PAM lab is up. Undo with: make pam CMD=stop"
    ;;

  stop)
    lab_ctl pam stop
    "$LAB_CTL" "$NODE" start
    log "wait for $NODE to be Ready"
    kubectl wait --for=condition=Ready "node/$NODE" --timeout=600s \
      || die "$NODE isn't Ready after 10 minutes; it stays cordoned. Check it, then: kubectl uncordon $NODE"
    kubectl uncordon "$NODE"
    silence_off
    log "$NODE is back. Pods return to it as they are rescheduled; local-path pods resume there now"
    ;;
esac

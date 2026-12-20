# Versions

Research done in December 2026. Sources conflicted in places, so confirm each pin on the project's own release page before deploying.

| Component | Pin in repo | Latest found | Status |
|---|---|---|---|
| Proxmox VE | 9.x (not pinned) | 9.3 | Current. 8 is end-of-life |
| k3s | `v1.36.7+k3s1` (SHA-256 checked against the release) | v1.36.7 (v1.36 channel), v1.37.3 (stable) | Current patch; v1.37 is a minor upgrade, not done |
| OpenTofu | `>= 1.8.0` (CI uses 1.13.11) | 1.13.11 | Current in CI |
| bpg/proxmox provider | `~> 0.110` (`tofu/`) and `~> 0.124` (`tofu/labs/`), both locked to `0.125.2` in their `.terraform.lock.hcl` | 0.125.2 resolved by `tofu init` | Dependabot moves both stacks in one PR; re-check the release notes before upgrading |
| Keycloak operator | 26.6.4 (vendored) | 26.6 line | Current in the upstream docs |
| cert-manager | `v1.21.3` | v1.21.3 (in the charts.jetstack.io index) | Current |
| CloudNativePG | chart `0.30.0` (operator 1.31.0) | 0.30.0 | Current |
| MetalLB | chart `0.16.2` | 0.16.2 | Current |
| kube-prometheus-stack | chart `96.2.1` (operator v0.95.2) | 96.2.1 | Current |
| Prometheus Operator CRDs | chart `33.0.2` (operator v0.95.2, matches kube-prometheus-stack 96.2.1) | 33.0.2 | Current; move with kube-prometheus-stack |
| Loki | chart `22.0.1` (grafana-community, Loki 3.7.11) | 22.0.1 | Current; rendered in CI |
| Alloy | chart `1.16.1` (grafana) | 1.16.1 (Alloy v1.22.1) | Current |
| Blackbox exporter | chart `12.1.1` (prometheus-community) | 12.1.1 (v0.30.0) | Current |
| Flux | not pinned (CLI) | 2.10.0 per endoflife.date; sources conflict | Use the newest CLI; `flux bootstrap github` |
| Pi-hole | `pihole/pihole:2026.11.0` | tag exists on Docker Hub | Pinned |
| Uptime Kuma | `louislam/uptime-kuma:2.5.13` | tag exists on Docker Hub | Pinned |
| PVE exporter | `prometheus-pve-exporter:3.12.0` | tag exists on ghcr.io | Pinned |
| Local models (second brain) | `qwen3.5:9b-q4_K_M` (chat) and `qwen3-embedding:0.6b` (search), in `mac-mini/models.txt` and `brain/_brain/config.json` | both pulled and run on the Mac mini, 2026-12-13 ([model report](../brain/reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md)) | In use |
| Second brain engine | no dependencies beyond Python 3.9+ and git (`brain/_brain/brain.py`) | — | Tests pass in CI on 3.12, 3.x and Apple's 3.9 |
| kubeconform | `v0.8.0` (CI) | v0.8.0 | Current |
| kustomize | `v5.8.3` (CI) | v5.8.3 | Current (December 2026) |
| yq | `v4.55.1` (CI) | v4.55.1 | Current (December 2026) |
| helm | `v3.22.2` (CI) | v3.22.2 (v4.3.3 is the next major) | Current in the v3 line |
| PAMv2 | `v0.4.0` and its digest (checked against ghcr.io) | v0.4.2 (18 December 2026) | Pinned by digest. The chart is the same as v0.1.1 apart from its version; v0.4.1 and v0.4.2 add features and dependency updates, not yet taken |
| Practice k3s (DevOps lab) | `v1.36.7+k3s1`, same SHA-256 as the platform | — | Moves with the platform's pin |
| Forgejo and its runner | `15.0.10` and `13.2.0`, SHA-256 checked (`ansible/roles/forgejo/defaults/main.yml`) | pinned in October 2026, not re-checked since | Check the release page before `make devops` |
| DevOps lab stack | Prometheus `3.13.6` (distroless) and Grafana `13.3.2`, both by digest (`labs/devops/monitoring-stack/kustomization.yaml`); kubectl `v1.36.5`, SHA-256 checked, in its workflow | pinned in October 2026, not re-checked since | Dependabot doesn't watch them; kubectl is within one minor of k3s |
| Debian 13 cloud image and CT template | builds `20261017-2634` and `13.6-1`, sha512 checked (`tofu/labs/variables.tf`) | pinned in October 2026 | Newer dated builds appear regularly |
| Debian 12 template for the k3s VMs | not pinned: you build one per node (VMIDs 9001–9003) | — | Debian 13 is what the lab VMs run; the two differ on purpose only until the templates are rebuilt |
| `community.sops` collection | `2.5.2` (`ansible/requirements.yml`) | — | Not watched by Dependabot |
| Console UI | Textual 8.2.8, PyYAML 6.0.4 (`tui/uv.lock`); uv 0.13.10 in CI | — | Tests pass in CI; Dependabot watches `tui/` |

## Checking a pin

- Upstream release pages: GitHub releases for k3s, Flux, MetalLB, PAMv2; the chart repos for Helm charts.
- `helm search repo <chart> --versions` after `helm repo update`.
- `tofu providers` and the Terraform registry for the provider.

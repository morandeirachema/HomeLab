# Versions

Research done in December 2026. Sources conflicted in places, so confirm each pin on the project's own release page before deploying.

| Component | Pin in repo | Latest found | Status |
|---|---|---|---|
| Proxmox VE | 9.x (not pinned) | 9.3 | Current. 8 is end-of-life |
| k3s | `v1.36.6+k3s1` | v1.36 line; v1.37 also listed | Confirm on the GitHub releases page |
| OpenTofu | `>= 1.8.0` (CI uses 1.8.5) | not checked | Check |
| bpg/proxmox provider | `~> 0.110`, locked to `0.125.2` in `tofu/.terraform.lock.hcl` | 0.125.2 resolved by `tofu init` | Re-check the locked version before upgrading |
| Keycloak operator | 26.6.4 (vendored) | 26.6 line | Current in the upstream docs |
| cert-manager | `v1.21.3` | v1.21.3 (latest patch found) | Confirm on charts.jetstack.io |
| CloudNativePG | chart `0.29.x` | operator 1.30.0 (June 2026) | Pin exactly |
| MetalLB | chart `0.16.x` | 0.16.1 (May 2026) | Current |
| kube-prometheus-stack | chart `87.x` | 87.19.0 | Pin exactly |
| Loki | chart `18.7.6` (grafana-community) | 18.7.6 (app 3.7.6) | Confirm the repo URL and chart version |
| Flux | not pinned (CLI) | 2.10.0 per endoflife.date; sources conflict | Use the newest CLI; `flux bootstrap github` |
| Pi-hole | `pihole/pihole:latest` | 2026 builds | Pin a tag |
| Uptime Kuma | `louislam/uptime-kuma:1` | — | Pin a full tag |
| Qwen | `qwen3.5:9b` | official Ollama library tag | Confirm with `ollama pull` |
| kubeconform | `v0.6.7` (CI) | — | Check |
| PAMv2 | `v0.1.1` and its digest | latest release v0.1.1 | Pinned by digest |

## Checking a pin

- Upstream release pages: GitHub releases for k3s, Flux, MetalLB, PAMv2; the chart repos for Helm charts.
- `helm search repo <chart> --versions` after `helm repo update`.
- `tofu providers` and the Terraform registry for the provider.

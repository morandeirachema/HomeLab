# ProxmoxCluster wiki

The home lab as code: a 3-node Proxmox VE cluster, k3s with an HA control plane, Flux GitOps, monitoring, Keycloak, PAM v2, a Pi-hole on a Synology NAS, and a Mac mini running a local model and an Obsidian second brain.

**The repository is the source of truth.** These pages explain the code in the repo. If a page and a file disagree, fix the page or the file in the same commit.

> Status: designed, statically validated in CI (`validate` workflow). Not yet applied to hardware.

## Pages

| Page | What it covers |
|---|---|
| [Architecture](Architecture) | Components, layers, network plan, hardware |
| [Bootstrap and deploy](Bootstrap-and-deploy) | The one-time steps and the order to apply everything |
| [Infrastructure (OpenTofu and Ansible)](Infrastructure-tofu-ansible) | VMs, host configuration, the k3s install |
| [Kubernetes and GitOps](Kubernetes-and-GitOps) | Flux layout, infrastructure services, TLS, ingress |
| [Applications](Applications) | Monitoring, Keycloak, PAM v2 |
| [DNS (Pi-hole)](DNS-Pi-hole) | Records, the NAS setup, the network rules |
| [Mac mini and second brain](Mac-mini-and-second-brain) | Ollama and Qwen, the Obsidian vault, Claude and Antigravity |
| [Secrets](Secrets) | What's secret, where it lives, how it's created |
| [CI pipeline](CI-pipeline) | What the validation workflow checks and what it doesn't |
| [Versions](Versions) | Pins, what was verified, and what isn't |
| [Gaps and open items](Gaps-and-open-items) | What's missing, ordered by priority |
| [Deferred: Wallix](Deferred-Wallix) | The PAM trial, parked until it has a home |
| [Not managed as code](Not-managed-as-code) | Subscriptions and the TV |

## Repository map

```
ansible/      Host configuration (Proxmox base, k3s servers)
tofu/         OpenTofu: k3s VMs
gitops/       Flux manifests: clusters/, infrastructure/, monitoring/, apps/
mac-mini/     Mac mini bootstrap: Brewfile, launchd agent, models
vault/        Obsidian vault skeleton
dns/          Pi-hole compose file (Synology)
docs/         Subscriptions and TV notes
wiki/         These pages
.github/      CI workflow
```

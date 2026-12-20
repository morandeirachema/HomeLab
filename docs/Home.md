# HomeLab wiki

The home lab as code: a 3-node Proxmox VE cluster, k3s with an HA control plane, Flux GitOps, monitoring, Keycloak, PAM v2, practice labs (DevOps, cyber range, CISSP), a Pi-hole on a Synology NAS, and a Mac mini running a local model and an Obsidian second brain (its engine is in `brain/`; its notes stay on the Mac mini).

**The repository is the source of truth.** These pages explain the code in the repo. If a page and a file disagree, fix the page or the file in the same commit. Every configured value is listed in [Settings](Settings.md).

> Status: the cluster is designed and statically validated in CI (`validate` workflow), not yet applied to hardware ([Roadmap](Roadmap.md)). The second brain runs on the Mac mini and is tested by the `brain` workflow.

## Pages

| Page | What it covers |
|---|---|
| [Setup](Setup.md) | Everything from bare hardware to the whole lab, in order, with the steps only you can do |
| [Manual setup](Manual-setup.md) | Everything the code can't do (hardware, router and switch, NAS, accounts, web UIs), in build order, with how to do each |
| [Settings](Settings.md) | Every configuration value, with the file that sets it |
| [Architecture](Architecture.md) | Components, layers, network plan, hardware |
| [Bootstrap and deploy](Bootstrap-and-deploy.md) | The one-time steps and the order to apply everything |
| [Infrastructure (OpenTofu and Ansible)](Infrastructure-tofu-ansible.md) | VMs, host configuration, the k3s install |
| [Kubernetes and GitOps](Kubernetes-and-GitOps.md) | Flux layout, infrastructure services, TLS, ingress |
| [Applications](Applications.md) | Monitoring and alerts, Keycloak, PAM v2 |
| [Keycloak lab](Keycloak-lab.md) | Keycloak setup for Grafana and Proxmox sign-in, and hands-on exercises |
| [Labs](Labs.md) | The practice labs: segments, gateway, build order, memory |
| [DevOps lab](DevOps-lab.md) | Practice k3s and Forgejo CI on the `devops` segment |
| [Cyber range](Cyber-range.md) | Kali and targets on the isolated `cyber` segment |
| [CISSP labs](CISSP-labs.md) | Optional projects, one per CISSP domain |
| [Remote access](Remote-access.md) | `make lab`, the console UI, Tailscale, certificates |
| [DNS (Pi-hole)](DNS-Pi-hole.md) | Records, the NAS setup, the network rules |
| [Mac mini and second brain](Mac-mini-and-second-brain.md) | Ollama and Qwen, the brain's engine and notes folder, Claude and Antigravity |
| [Secrets](Secrets.md) | What's secret, where it lives, how it's created |
| [CI pipeline](CI-pipeline.md) | What the two workflows and Dependabot check, and what they don't |
| [Versions](Versions.md) | Pins, what was verified, and what isn't |
| [Roadmap](Roadmap.md) | What comes next, in order: before the build, the build, first-deploy checks, what isn't built yet |
| [Gaps and open items](Gaps-and-open-items.md) | Every gap found and fixed, and the details of each open item |
| [PAM lab](PAM-lab.md) | WALLIX Bastions and Access Managers, Keycloak and an AD DC, in place of k3s-3 |
| [Not managed as code](Not-managed-as-code.md) | Subscriptions, and YouTube ads on the LG TV (webOS) |

## Reading the diagrams

The overview diagrams are SVG files in `docs/img/`, with each service's logo. The Mermaid diagrams on the other pages share one colour code:

| Colour | Means |
|---|---|
| Orange | Proxmox hosts, and what OpenTofu and Ansible do to them |
| Blue | Kubernetes and Flux |
| Red | Monitoring and logs |
| Purple | Identity and apps (Keycloak, PAM v2) |
| Green | Labs |
| Pink | Second brain |
| Yellow | Secrets and certificates |
| Grey | Outside the cluster: GitHub, the NAS, the Mac mini, Telegram |
| White, dashed | A step you do by hand |

## Repository map

```
ansible/      Host configuration (Proxmox base and access, k3s servers) and the lab playbooks
tofu/         OpenTofu: k3s VMs; tofu/labs/ for the labs
config/       labs.yml: the labs, declared once
labs/         The DevOps lab's CI-deployed stack
scripts/      lab-ctl, OVA and Kali import
tui/          Console UI (make tui)
gitops/       Flux manifests: clusters/, infrastructure/, monitoring/, apps/
mac-mini/     Mac mini bootstrap: Brewfile, launchd agent, models
brain/        Second brain engine (notes live in ~/Notes, not here)
dns/          Pi-hole compose file (Synology)
docs/         These pages
.github/      CI workflows (validate, brain), Dependabot
```

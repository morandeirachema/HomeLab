# CISSP labs (optional)

CISSP is a knowledge exam with no lab requirement. These eight optional projects, one per domain, use the controls this lab really has: you assess them, test them, find where they fall short, and write that down the way the exam expects you to think. Each project names the exam-outline objectives it exercises. The domains, weights and objective titles are quoted from ISC2's [CISSP exam outline](https://www.isc2.org/certifications/cissp/cissp-certification-exam-outline), effective April 15, 2024.

Write each deliverable as a short Markdown file under `study/cissp/` in your notes folder (`~/Notes/02-Projects/`), not in this repository: it is public, and a risk register or an access review of your own lab is a map for an attacker. The notes folder is a git repository too, so the history is kept, which is itself domain 7's change management. Guests an exercise needs go under `labs.cissp.vms` in `config/labs.yml` (VMIDs 4000–4999), on the segment the exercise names.

| # | Domain (weight) | Project | Lab parts |
|---|---|---|---|
| 1 | Security and Risk Management (16%) | [Risk register and threat model](#1-risk-register-and-threat-model) | the whole lab |
| 2 | Asset Security (10%) | [Data inventory and retention](#2-data-inventory-and-retention) | secrets, logs, metrics, state |
| 3 | Security Architecture and Engineering (13%) | [Design review of the segmentation](#3-design-review-of-the-segmentation) | VLANs, SDN, `labgw`, k3s |
| 4 | Communication and Network Security (13%) | [Firewall rule review](#4-firewall-rule-review) | `labgw`'s nftables and dnsmasq, the VRRP firewall |
| 5 | Identity and Access Management (13%) | [Least privilege and SSO](#5-least-privilege-and-sso) | Proxmox RBAC, the OpenTofu token, Keycloak |
| 6 | Security Assessment and Testing (12%) | [Control testing and report](#6-control-testing-and-report) | the isolation test, Lynis, CI |
| 7 | Security Operations (13%) | [Detection, patching and a restore test](#7-detection-patching-and-a-restore-test) | Prometheus alerts, Loki, unattended upgrades, snapshots |
| 8 | Software Development Security (10%) | [Supply chain of the lab](#8-supply-chain-of-the-lab) | CI, pins, image and package verification |

## 1. Risk register and threat model

**Objectives:** 1.9 Understand and apply risk management concepts; 1.10 Understand and apply threat modeling concepts and methodologies; 1.11 Apply Supply Chain Risk Management (SCRM) concepts.

**Do:** List the lab's assets (the nodes, the k3s VMs, `labgw`, the NAS and its Pi-hole, the age key, the OpenTofu token, Keycloak's database). Then threats, likelihood, impact and a treatment for each risk: accept, mitigate, transfer or avoid. Start from risks this repo already documents:

- Third-party target images in the range ([Cyber range](Cyber-range.md#rules-of-engagement)).
- Lab isolation depends on the switch carrying VLANs 120 and 130 without an IP interface on them ([Labs](Labs.md#the-gateways-policy)).
- `internet: false` nets can still resolve public names through `labgw`, a path out over DNS.
- `labgw` runs on `pve01` only, and the Pi-hole is a single DNS server ([Architecture](Architecture.md)).
- Losing two Proxmox nodes loses quorum, and there is no UPS ([Gaps](Gaps-and-open-items.md)).
- The accepted risks in [SECURITY.md](../SECURITY.md), such as etcd metrics over plain HTTP.

**Deliverable:** `study/cissp/01-risk-register.md`: a table with one row per risk and an owner (you), plus a short threat model of `labgw` or of the Keycloak sign-in using a method of your choice (STRIDE, for example).

**Done when:** every *mitigate* row points to a control in this repo or an issue to build one, and every *accept* row says why.

## 2. Data inventory and retention

**Objectives:** 2.1 Identify and classify information and assets; 2.4 Manage data lifecycle; 2.5 Ensure appropriate asset retention (e.g., End of Life (EOL), End of Support).

**Do:** Classify every kind of data the lab holds, and record where it lives, who can read it and how long it is kept. All of it is in the code ([Secrets](Secrets.md), [Settings](Settings.md)):

- the age key and the SOPS-encrypted files; the `sops-age` secret in the cluster;
- the OpenTofu token, `~/.config/proxmox-cluster/tofu-api-token`, mode 0600 (`proxmox_access`);
- Keycloak's users and sessions in Postgres (CloudNativePG, two instances);
- logs in Loki (7 days, enforced by the compactor) and metrics in Prometheus (15 days or 20 GB);
- the OpenTofu state, local and git-ignored. Find out what it contains.

Then look up each component's support end date on its vendor's page: Debian 12 and 13, Proxmox VE 9, k3s's minor line, Keycloak 26. Don't guess them.

**Deliverable:** `study/cissp/02-data-inventory.md`: classification, location, access, retention, disposal, and an EOL table with a source link per date.

**Done when:** each retention value in the table matches the setting that enforces it, and you have checked it on the running system.

## 3. Design review of the segmentation

**Objectives:** 3.1 Research, implement and manage engineering processes using secure design principles; 3.5 Assess and mitigate the vulnerabilities of security architectures, designs, and solution elements.

**Do:** For each principle, find where the lab applies it and where it doesn't: least privilege, defence in depth, secure defaults, fail securely, separation of duties, keep it simple. Some places to start:

- the gateway's default-drop chains, and the isolated `cyber` net;
- Prometheus, Alertmanager and Loki with no ingress (cluster-only);
- `collector: false` by default on isolated nets;
- unprivileged containers (`labgw`);
- the lab CA and TLS everywhere, including Traefik re-encrypting to Keycloak;
- `labgw` as a single choke point, which is also a single point of failure.

**Deliverable:** `study/cissp/03-design-review.md`: principle → evidence → gap → proposed change.

**Done when:** each gap has a proposed change you could make in `config/labs.yml`, a role or a manifest.

## 4. Firewall rule review

**Objectives:** 4.1 Apply secure design principles in network architectures; 4.2 Secure network components.

**Do:** On `labgw`, dump the live ruleset (`nft list ruleset`) and justify every rule against [the policy table](Labs.md#the-gateways-policy). Do the same for the VRRP peer firewall on a k3s VM (`iptables -L VRRP-PEERS -n`). Look for rules that are broader than they need to be (`gateway.mgmt_cidr` is a candidate). Then answer from primary sources: does VLAN tagging give confidentiality? Does VXLAN encrypt (RFC 7348)? What does that mean for lab traffic crossing the home switch?

**Deliverable:** `study/cissp/04-rule-review.md`: rule → purpose → verdict (keep, tighten, remove).

**Done when:** every rule has a verdict, and each *tighten* has been tried with `make gateway` and the [isolation test](Cyber-range.md#check-the-isolation-first).

## 5. Least privilege and SSO

**Objectives:** 5.2 Design identification and authentication strategy (e.g., people, devices, and services); 5.4 Implement and manage authorization mechanisms; 5.5 Manage the identity and access provisioning lifecycle.

**Do:**

1. **The OpenTofu token.** `proxmox_access` gives `tofu@pve` and its privsep token the `TofuProvisioner` role on `/`. Design a narrower grant: which paths (pools, storage, SDN, nodes) and which privileges do the two OpenTofu stacks really need? Test it with `tofu plan`/`apply` in `tofu/` and `make labs-plan`/`labs-apply`.
2. **Single sign-on.** Review the Keycloak setup ([Keycloak lab](Keycloak-lab.md)): who is in `lab-admins`, what `Administrator` on `/` allows in Proxmox, whether `PVEAuditor` is enough for viewers, and what happens to a user removed from a group (`groups-overwrite`). Turn on OTP and record the result.
3. **Account review.** Run `pveum user list`, `pveum acl list` and Keycloak's user list, and justify every entry. Write a joiner/mover/leaver procedure for the lab.

**Deliverable:** `study/cissp/05-access-review.md`: the current grants, the proposed grants and the test result, a token rotation procedure, and the access lifecycle.

**Done when:** the narrower grant works for a full apply of both stacks, or the review explains which privilege blocked it and why it stays.

## 6. Control testing and report

**Objectives:** 6.2 Conduct security control testing; 6.4 Analyze test output and generate report.

**Do:**

1. **Isolation.** Run the range's [isolation test](Cyber-range.md#check-the-isolation-first) and record each result.
2. **Host audit.** Run Lynis on `labgw` and on a k3s VM. Debian packages it (`lynis`, [packages.debian.org](https://packages.debian.org/trixie/lynis)).
3. **Continuous checks.** CI runs on every push ([CI pipeline](CI-pipeline.md)): the alert-rule unit tests, kubeconform, ansible-lint, the labs stack's offline plan, gitleaks. Write down what it tests and what it can't, such as behaviour on a live cluster.

**Deliverable:** `study/cissp/06-assessment-report.md`: scope, method, findings ranked by risk, a remediation for each, and exceptions with their justification (the DNS path from project 1 is a candidate).

**Done when:** every finding is fixed, ticketed, or accepted as an exception, and nothing is left unaddressed.

## 7. Detection, patching and a restore test

**Objectives:** 7.2 Conduct logging and monitoring activities; 7.8 Implement and support patch and vulnerability management; 7.9 Understand and participate in change management processes; 7.12 Test Disaster Recovery Plans (DRP).

**Do:**

1. **Detection.** Write a Loki or Prometheus alert for an event you can trigger, for example repeated failed SSH logins on a node (`{job="syslog", app=~"sshd.*"} |= "Failed password"`, from `make logs`; newer OpenSSH logs as `sshd-session`) or failed Keycloak sign-ins. Put it in `gitops/monitoring/alert-rules.yaml` with a promtool unit test, the way the existing rules are tested, and trigger it on purpose. Check it reaches Telegram. The range's [blue side](Cyber-range.md#the-blue-side) gives you a second log source.
2. **Patching.** Find out what patches what:
   - the k3s VMs, `labgw` and the DevOps VMs: Debian's unattended upgrades (`debian_autoupdates`);
   - k3s: only by changing `k3s_server_version` ([Bootstrap and deploy](Bootstrap-and-deploy.md));
   - Helm charts: pinned, changed by hand ([Versions](Versions.md));
   - the Proxmox nodes: by hand (`apt full-upgrade`).

   Is any gap acceptable?
3. **Restore.** Snapshot a DevOps VM (`make lab LAB=devops CMD=snapshot NAME=drill`), break it, roll it back, and time it. Then do the same for a CloudNativePG instance: delete its pod and PVC and watch the cluster rebuild it from the other instance. Those are your measured recovery times.

**Deliverable:** `study/cissp/07-operations.md`: the alert rule and its test, the patch matrix, and the restore records. Add a tabletop answer to "`pve01` dies on a Saturday": what stops (the exporter's view, `labgw`), what keeps running (k3s with two servers), what you do, in order.

**Done when:** the alert fired on the test event, and both restores worked.

## 8. Supply chain of the lab

**Objectives:** 8.2 Identify and apply security controls in software development ecosystems; 8.4 Assess security impact of acquired software.

**Do:** For every third-party component, write down how its integrity is checked, or that it isn't:

- GitHub Actions, pinned by commit SHA; Dependabot's updates;
- CI tools, pinned by version and SHA-256 in `.github/workflows/validate.yml`;
- the OpenTofu provider, whose hashes are in `.terraform.lock.hcl`;
- k3s, by SHA-256 from the release's `sha256sum-amd64.txt`;
- Helm charts, pinned by version only (no signature check), and the vendored Keycloak operator;
- Kali's image, signature and SHA-256 (`scripts/kali-fetch.sh`);
- OVAs, checked against their manifest, although a missing manifest is only a warning (`scripts/ova-unpack.sh`);
- the Debian cloud image and container template, by sha512;
- container images: by tag for most, by digest for PAM v2.

**Deliverable:** `study/cissp/08-supply-chain.md`: component → source → integrity check → residual risk.

**Done when:** every component has a row, and each "no check" row has a decision: add one, or accept the risk with a reason.

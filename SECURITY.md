# Security

This is one person's home lab, in a public repository. It isn't a product, and nothing here is audited. The repository holds code and documentation only: no secret, no state file and no note from the second brain belongs in it.

## Reporting

Open a private security advisory on GitHub (Security tab > Report a vulnerability) once private vulnerability reporting is enabled for this repository; until then, contact the repository owner directly. Don't open a public issue for a secret or an exposed service.

## Baseline

- Secrets are SOPS-encrypted with age. No plain-text secret is committed. See [docs/Secrets.md](docs/Secrets.md).
- Lab names use TLS from a lab CA (ECDSA P-256). Leaf certificates last 90 days by default; the CA lasts 5 years.
- k3s encrypts Secrets at rest (`--secrets-encryption`). The kubeconfig is mode 0600.
- Container images are pinned by digest where the upstream provides one (PAMv2), and by full version tag otherwise. Helm charts are pinned to exact versions.
- GitHub Actions are pinned to commit SHAs, and Dependabot proposes updates.
- Prometheus, Alertmanager and Loki have no login, so they are not published on the LAN (no Ingress, no DNS name).
- The Proxmox API is verified by default (`pve_insecure = false` in `tofu/variables.tf`). The templates ship `pve_insecure = true` and the exporter's `verify_ssl: false` only until the nodes serve lab-CA certificates (docs/Setup.md, part 8), then both are switched on.
- The k3s binary is downloaded from its release and checked against the pinned SHA-256. No install script is run.
- Ansible secrets are SOPS-encrypted and decrypted only at run time (`community.sops` vars plugin). `keepalived.conf`, which holds the VRRP password, is mode 0600.
- CI scans the repo for committed secrets (gitleaks). The full history was scanned before the repository became public (December 2026).
- The second brain's notes are never in this repository: they live in a separate git repository on the Mac mini with no remote, and the engine refuses to run from this checkout. Machine-specific settings (the NAS share) stay in that folder's `brain.config.json`. Before each commit the engine holds back files that look like they contain a token, a key or a password.
- Alertmanager reads the Telegram bot token and chat ID from files mounted from a SOPS-encrypted Secret (`bot_token_file`, `chat_id_file`), never from its config.

## Known accepted risks

- Pi-hole admin is HTTPS on port 443 with the lab CA; port 80 only redirects to HTTPS (`80r,443s`). Confirm the redirect on the first deploy.
- Ollama listens on localhost only, so the LAN can't reach it. Remote use goes through an SSH tunnel.
- VRRP (keepalived) uses PASS authentication: plaintext, exactly 8 characters. Only the three k3s servers may send VRRP (iptables on each node, reapplied at boot by `vrrp-firewall.service`). This reduces the risk; it doesn't remove it.
- etcd metrics are served over plain HTTP on each k3s VM (`<node IP>:2381`, `--etcd-expose-metrics`) so Prometheus can scrape them. They're read-only and on VLAN 20; the etcd client and peer ports stay TLS with client certificates.
- The log collector (Alloy, `10.10.20.31:1514`) takes plain-TCP syslog from anything the lab gateway lets through, the DevOps net included, where CI jobs run, and a sender can set any `host` label. The Service keeps the sender's address, but a NetworkPolicy wouldn't help much: the DevOps VMs are legitimate senders, and CI jobs on them leave from the same address. Loki caps the intake (1 MB/s, `limits_config` in `gitops/monitoring/loki.yaml`), so a flood loses logs rather than filling the VM disk that etcd shares; treat `host` in syslog lines as a claim, not a fact.
- PAMv2's database URL uses `sslmode=require`, not `verify-full`. The chart can't mount the database CA, so `verify-full` needs a chart change in the PAMv2 repo. Traffic stays inside the cluster behind a NetworkPolicy.

## Don't

- Don't commit tokens, keys, kubeconfigs, `.env` files, or `terraform.tfvars`.
- Don't commit notes, and don't add a git remote to the notes folder unless it is a private repository.
- Don't create API tokens with `--privsep 0`. Use a dedicated user and a token with limited privileges.

# Security

This is a private home lab. It isn't a product, and nothing here is audited.

## Reporting

Open a private security advisory on GitHub (Security tab > Report a vulnerability), or contact the repository owner directly. Don't open a public issue for a secret or an exposed service.

## Baseline

- Secrets are SOPS-encrypted with age. No plain-text secret is committed. See [docs/Secrets.md](docs/Secrets.md).
- Lab names use TLS from a lab CA (ECDSA P-256). Leaf certificates last 90 days by default; the CA lasts 5 years.
- k3s encrypts Secrets at rest (`--secrets-encryption`). The kubeconfig is mode 0600.
- Container images are pinned by digest where the upstream provides one (PAMv2). Other images need tags; see the open items.
- GitHub Actions are pinned to commit SHAs, and Dependabot proposes updates.
- The Proxmox API is verified by default (`pve_insecure = false`). This needs the lab CA on each Proxmox node first, see docs/Bootstrap-and-deploy.md.
- The k3s binary is downloaded from its release and checked against the pinned SHA-256. No install script is run.

## Known accepted risks

- Pi-hole admin is HTTPS on port 443 with the lab CA. Confirm on the first deploy that HTTP is off.
- Ollama listens on localhost only, so the LAN can't reach it. Remote use goes through an SSH tunnel.
- VRRP (keepalived) uses PASS authentication: plaintext, exactly 8 characters. Only the three k3s servers may send VRRP (iptables on each node). This reduces the risk; it doesn't remove it.
- PAMv2's database URL uses `sslmode=require`, not `verify-full`. The chart can't mount the database CA, so `verify-full` needs a chart change in the PAMv2 repo. Traffic stays inside the cluster behind a NetworkPolicy.

## Don't

- Don't commit tokens, keys, kubeconfigs, `.env` files, or `terraform.tfvars`.
- Don't create API tokens with `--privsep 0`. Use a dedicated user and a token with limited privileges.

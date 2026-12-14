# CI pipeline

Workflow: `.github/workflows/validate.yml`. Runs on push to `main` and on pull requests. It runs on GitHub-hosted runners and needs no secrets or cluster access.

Every downloaded tool is pinned to a version and checked against a SHA-256 written in the workflow (`env:` at the top), so a replaced release asset fails the job.

```mermaid
flowchart LR
  ev["Push to main<br/>or pull request"] --> tofu["tofu<br/>fmt · validate · test"]
  ev --> ans["ansible<br/>yamllint · ansible-lint · syntax"]
  ev --> man["manifests<br/>kustomize · kubeconform + CRDs"]
  ev --> helm["helm<br/>render HelmReleases · kubeconform"]
  ev --> chk["checks<br/>shellcheck · compose · actionlint<br/>promtool · gitleaks"]
  ev --> tui["tui<br/>console UI tests"]
```

| Job | Checks |
|---|---|
| `tofu` | `tofu fmt -check -recursive`, `tofu init -backend=false`, `tofu validate`, `tofu test` (`tofu/tests/`: plan-only with a mocked Proxmox provider; checks each VM clones its own node's template, the DNS setting, and that a node without a template is refused). For `tofu/labs`: `validate`, then an offline plan (empty state, no refresh, a TEST-NET endpoint, a dummy token) that runs every precondition on `config/labs.yml` and the inventory |
| `ansible` | `yamllint -d relaxed` on `ansible`, `dns`, `config`, `gitops` and `labs` (vendored Keycloak manifests excluded); `ansible-lint --profile production` on `site.yml` and every playbook in `ansible/playbooks/`; installs `ansible/requirements.yml` and runs `--syntax-check` on each of them from `ansible/`, so `ansible.cfg` and the SOPS vars plugin load |
| `manifests` | `kubectl kustomize` on the kustomizations; `kubeconform -strict` on all of `gitops/`, with CRD schemas from the community catalog (datreeio/CRDs-catalog). Only kustomize files and CRD definitions are skipped; a missing schema fails. Also the DevOps lab's stack (`kubectl kustomize labs/devops/monitoring-stack`) |
| `tui` | Installs uv 0.13.10 and runs the console UI's tests from `tui/uv.lock` (`uv run --project tui --locked pytest -q tui`), against a fake Proxmox API |
| `helm` | `.github/scripts/render-helmreleases.py` renders every HelmRelease with its own values (`helm template`, chart from its HelmRepository or GitRepository), then `kubeconform -strict` checks the output |
| `checks` | `shellcheck` on `mac-mini/*.sh` and `scripts/*.sh`; `docker compose config` on the Pi-hole file (dummy `.env` values); `actionlint` on the workflow; `promtool check rules` and `promtool test rules` on the alert rules (`.github/tests/alert-rules.test.yaml`); `gitleaks` for committed secrets |

## What it doesn't check

- Live behaviour: no cluster, no `tofu plan` against Proxmox, no Flux dry run against an API server.
- SOPS decryption (no keys in CI) and whether the encrypted secret files exist.
- Freshness of version pins (Dependabot covers the GitHub Actions, the OpenTofu provider and the Pi-hole image).

## Failures seen so far, and how they were fixed

- ansible-lint: role variables needed the `k3s_server_` prefix, and the install script was piped through `sh`. Fixed with `get_url` and an environment-based command.
- kustomize: the cluster kustomization included files outside its directory. Fixed by making `gitops/infrastructure` a directory with its own kustomization.
- December 2026 audit: kubeconform skipped 33 of 61 resources (every CRD-based object), and the Helm values were never rendered. A Loki values error that would have blocked the install went unnoticed. The `helm` job and the CRD schema catalog close that gap.

## Running the checks locally

Install the tools first (on your laptop, your choice). Then run the same commands as the jobs above. For the `helm` job: `python .github/scripts/render-helmreleases.py . rendered` (needs `helm`, `git` and PyYAML).

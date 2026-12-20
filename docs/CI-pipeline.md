# CI pipeline

Two workflows, both on GitHub-hosted runners with no secrets and no cluster access:

| Workflow | File | Runs on | Covers |
|---|---|---|---|
| `validate` | `.github/workflows/validate.yml` | every push to `main` and every pull request | the platform, the labs and the console UI |
| `brain` | `.github/workflows/brain.yml` | pushes to `main` and pull requests that change `brain/` | the second brain's engine and its docs |

Every tool `validate` downloads is pinned to a version and checked against a SHA-256 written in the workflow (`env:` at the top), so a replaced release asset fails the job. Actions are pinned to commit SHAs in both workflows.

```mermaid
flowchart LR
  ev["Push to main<br/>or pull request"]
  subgraph validate["validate · always"]
    tofu["tofu<br/>fmt · validate · test<br/>labs: validate · offline plan"]
    ans["ansible<br/>yamllint · ansible-lint · syntax"]
    man["manifests<br/>kustomize · SOPS encrypted?<br/>kubeconform + CRDs · DevOps lab stack"]
    helm["helm<br/>render HelmReleases · kubeconform"]
    chk["checks<br/>shellcheck · compose · actionlint<br/>promtool · gitleaks"]
    tui["tui<br/>console UI tests"]
  end
  subgraph brain["brain · only when brain/ changes"]
    bt["test (Python 3.12, 3.x)<br/>engine and docs tests · shellcheck<br/>link-vault.sh smoke test"]
    bs["system-python (macOS)<br/>the same tests on Apple's python3"]
  end
  ev --> tofu & ans & man & helm & chk & tui
  ev -- "brain/**" --> bt & bs
  dep["Dependabot · weekly"] -. "update PRs" .-> ev

  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cBrain fill:#FBE0EC,stroke:#BF3989,color:#1F2328
  class ev,dep,chk cExt
  class tofu,ans cPve
  class man,helm cK8s
  class tui cLab
  class bt,bs cBrain
```

## `validate`

| Job | Checks |
|---|---|
| `tofu` | `tofu fmt -check -recursive`, `tofu init -backend=false`, `tofu validate`, `tofu test` (`tofu/tests/`: plan-only with a mocked Proxmox provider; checks each VM, its image download and its vendor data are on its own node, the image is Debian 13 checked by sha512, the vendor data installs the guest agent, and the DNS setting). For `tofu/labs`: `validate`, then an offline plan (empty state, no refresh, a TEST-NET endpoint, a dummy token) that runs every precondition on `config/labs.yml` and the inventory |
| `ansible` | `yamllint -d relaxed` on `ansible`, `dns`, `config`, `gitops` and `labs` (vendored Keycloak manifests excluded); `ansible-lint --profile production` on `site.yml` and every playbook in `ansible/playbooks/`; installs `ansible/requirements.yml` and runs `--syntax-check` on each of them from `ansible/`, so `ansible.cfg` and the SOPS vars plugin load |
| `manifests` | `kustomize build` (pinned, SHA-256 checked) on the kustomizations; every `*.sops.yaml` must hold a `sops:` block (a plaintext one fails); `kubeconform -strict` on all of `gitops/`, with CRD schemas from the community catalog (datreeio/CRDs-catalog). Only kustomize files, CRD definitions and the encrypted `*.sops.yaml` files (their `secrets.example.yaml` twins are checked) are skipped; a missing schema fails. Also the DevOps lab's stack (`kustomize build labs/devops/monitoring-stack`) |
| `tui` | Installs uv 0.13.10 and runs the console UI's tests from `tui/uv.lock` (`uv run --project tui --locked pytest -q tui`), against a fake Proxmox API |
| `helm` | `.github/scripts/render-helmreleases.py` renders every HelmRelease with its own values (`helm template`, chart from its HelmRepository or GitRepository), then `kubeconform -strict` checks the output |
| `checks` | `shellcheck` on `mac-mini/bootstrap.sh`, `mac-mini/macos.sh` and `scripts/*.sh`; `docker compose config` on the Pi-hole file (dummy `.env` values); `actionlint` on both workflows; `promtool check rules` and `promtool test rules` on the alert rules (`.github/tests/alert-rules.test.yaml`); `gitleaks` for committed secrets, on the files and on each new commit (full checkout), since a secret removed again inside a pull request still lands in the history |

## `brain`

| Job | Checks |
|---|---|
| `test` (Python 3.12 and 3.x, Ubuntu) | `python -W error -m unittest discover -s _brain/tests`: the engine's tests, with no Ollama, and the docs tests, which fail when a command, option or config key isn't documented or a link is broken. `shellcheck` on `brain` and `link-vault.sh`. A smoke test: `link-vault.sh` builds a notes folder twice (the second run must change nothing), the folder has no git remote, the engine runs through the links, and it refuses to run from the checkout |
| `system-python` (macOS) | the same tests on `/usr/bin/python3`, the Python the brain's launchd service runs on |

Locally: `make brain-test`.

## Dependabot

`.github/dependabot.yml`, weekly: the GitHub Actions in both workflows, the OpenTofu provider in `tofu/` and `tofu/labs/` (grouped, so both stacks move in one pull request), the console UI's Python dependencies (`tui/`, uv) and the Pi-hole image tag (`dns/`). Not covered, so check them by hand ([Versions](Versions.md)): Helm chart versions, container images in `gitops/`, the vendored Keycloak operator, the k3s pin, the tool and pip versions in `validate.yml`, the Ansible collection, and the DevOps lab's pins (Forgejo, its runner, the stack's image digests and kubectl).

## What it doesn't check

- Live behaviour: no cluster, no `tofu plan` against Proxmox, no Flux dry run against an API server.
- SOPS decryption (no keys in CI) and whether the encrypted secret files exist.
- The lab playbooks and roles beyond lint and syntax: nothing runs them against a host.
- The DevOps lab's `prometheus.yml`, dashboard and Forgejo workflow (only the manifests' schemas are checked).
- Freshness of the pins Dependabot doesn't watch (see above).
- The brain against a real model: its tests stub Ollama. `./brain eval` measures triage and search on the real notes, on the Mac mini.

## Failures seen so far, and how they were fixed

- ansible-lint: role variables needed the `k3s_server_` prefix, and the install script was piped through `sh`. Fixed with `get_url` and an environment-based command.
- kustomize: the cluster kustomization included files outside its directory. Fixed by making `gitops/infrastructure` a directory with its own kustomization.
- December 2026 audit: kubeconform skipped 33 of 61 resources (every CRD-based object), and the Helm values were never rendered. A Loki values error that would have blocked the install went unnoticed. The `helm` job and the CRD schema catalog close that gap.

## Running the checks locally

The Mac mini's Brewfile installs the tools (`mac-mini/Brewfile`); on another machine install them yourself. `make labs-check` runs the labs' offline checks and the console UI tests, `make brain-test` the brain's. For the rest, run the same commands as the jobs above. For the `helm` job: `python .github/scripts/render-helmreleases.py . rendered` (needs `helm`, `git` and PyYAML).

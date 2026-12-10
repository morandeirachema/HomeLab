# CI pipeline

Workflow: `.github/workflows/validate.yml`. Runs on push to `main` and on pull requests. It runs on GitHub-hosted runners and needs no secrets or cluster access.

| Job | Checks |
|---|---|
| `tofu` | `tofu fmt -check -recursive`, `tofu init -backend=false`, `tofu validate` |
| `ansible` | `yamllint -d relaxed ansible gitops`, `ansible-lint ansible/site.yml` |
| `manifests` | `kubectl kustomize` on the four kustomizations, then `kubeconform -strict -ignore-missing-schemas` on the gitops folders (skipping Kustomization objects) |
| `scripts` | `shellcheck mac-mini/bootstrap.sh` |

## What it doesn't check

- Live behaviour: no cluster, no `tofu plan` against Proxmox, no Flux dry run.
- Helm chart values against their schemas.
- Secret presence or SOPS decryption.
- Version pins are not checked for freshness.

## Failures seen so far, and how they were fixed

- ansible-lint: role variables needed the `k3s_server_` prefix, and the install script was piped through `sh`. Fixed with `get_url` and an environment-based command.
- kustomize: the cluster kustomization included files outside its directory. Fixed by making `gitops/infrastructure` a directory with its own kustomization.

## Running the checks locally

Install the tools first (on your laptop, your choice). Then run the same commands as the jobs above.

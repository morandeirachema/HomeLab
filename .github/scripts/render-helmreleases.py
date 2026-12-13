#!/usr/bin/env python3
"""Render every Flux HelmRelease under gitops/ with its own values, the way helm-controller would.

For each HelmRelease the chart is fetched from its HelmRepository (URL read from the
HelmRepository objects in the repo) or from its GitRepository (cloned at the pinned tag),
then rendered with `helm template` using spec.values. Each render is written to OUT_DIR
for a schema check (kubeconform). Exits non-zero if any chart fails to render.

Usage: render-helmreleases.py <repo root> <out dir>
Needs: helm and git on PATH, PyYAML.
"""
import pathlib
import subprocess
import sys
import tempfile

import yaml

KUBE_VERSION = "1.36.0"
# Capabilities the cluster has (Prometheus Operator CRDs, Traefik CRDs), so charts that
# gate templates on them render the same objects as in the cluster.
API_VERSIONS = ["monitoring.coreos.com/v1", "traefik.io/v1alpha1"]


def docs(root):
    for path in sorted(root.glob("gitops/**/*.y*ml")):
        for doc in yaml.safe_load_all(path.read_text()):
            if isinstance(doc, dict):
                yield path, doc


def main():
    root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    sources = {}
    releases = []
    for path, doc in docs(root):
        kind, meta = doc.get("kind"), doc.get("metadata", {})
        if kind in ("HelmRepository", "GitRepository"):
            sources[(kind, meta.get("namespace"), meta["name"])] = doc["spec"]
        elif kind == "HelmRelease":
            releases.append((path, doc))

    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        for path, hr in releases:
            name, ns = hr["metadata"]["name"], hr["metadata"]["namespace"]
            spec = hr["spec"]["chart"]["spec"]
            ref = spec["sourceRef"]
            src = sources.get((ref["kind"], ref.get("namespace", ns), ref["name"]))
            if src is None:
                failed.append(f"{name}: source {ref} not found in the repo")
                continue
            values = pathlib.Path(tmp, f"{name}.values.yaml")
            values.write_text(yaml.safe_dump(hr["spec"].get("values") or {}))
            if ref["kind"] == "HelmRepository":
                chart = ["--repo", src["url"], spec["chart"], "--version", str(spec["version"])]
            else:  # GitRepository: clone at the pinned tag, chart is a path in the repo
                checkout = pathlib.Path(tmp, f"git-{ref['name']}")
                if not checkout.exists():
                    subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "-q", "--depth", "1", "--branch",
                                    src["ref"]["tag"], src["url"], str(checkout)], check=True)
                chart = [str(checkout / spec["chart"])]
            cmd = ["helm", "template", name, *chart, "--namespace", ns, "-f", str(values),
                   "--kube-version", KUBE_VERSION]
            for api in API_VERSIONS:
                cmd += ["--api-versions", api]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                failed.append(f"{name} ({path}): {result.stderr.strip()}")
                print(f"FAIL  {name}")
                continue
            pathlib.Path(out, f"{ns}-{name}.yaml").write_text(result.stdout)
            print(f"ok    {name}: {result.stdout.count(chr(10) + 'kind:')} objects")

    if failed:
        print("\nRender failures:\n" + "\n".join(failed), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

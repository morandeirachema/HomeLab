# Deferred: Wallix

Wallix Bastion and Wallix AM are a one-month trial. They aren't on this cluster for now.

## What's left in the repo

- `tofu/variables.tf`: the two VM entries are commented out (`wallix-bastion` on VMID 301 and `wallix-am` on VMID 302, VLAN 40). The `wallix` resource in `main.tf` creates nothing while the map is empty.
- `README.md`: a line under open items.

## When it starts

1. Decide where it runs. Not on these three nodes, for now.
2. Get the trial image and licence from WALLIX first, so the trial clock isn't spent on setup.
3. Check the WALLIX 12.3 deployment guide for hypervisor support and minimum resources. The search didn't find these.
4. Re-enable the entries (or add them for the new host), then run `tofu plan`.
5. The application configuration isn't code. Keep notes in the wiki.

The trial length is one month, according to a review site. Confirm with WALLIX.

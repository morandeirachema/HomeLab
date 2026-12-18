# Deferred: Wallix

Wallix Bastion and Wallix AM are a one-month trial. They aren't on this cluster for now.

## What's left in the repo

- `tofu/variables.tf`: the two VM entries are commented out (`wallix-bastion` on VMID 301 and `wallix-am` on VMID 302, VLAN 40). The `wallix` resource in `main.tf` creates nothing while the map is empty.
- `gitops/apps/pam-v2/release.yaml`: PAM v2's NetworkPolicy already allows egress to VLAN 40.
- `README.md`: a row in the lab table.

## When it starts

1. It runs as the PAM lab: two Access Managers, two Bastions, Keycloak and an AD domain controller, with the other labs and k3s-3 stopped. Layout: [Labs: Two labs, one at a time](Labs.md#two-labs-one-at-a-time).
2. Get the trial image and licence from WALLIX first, so the trial clock isn't spent on setup.
3. Hypervisor: the Bastion 12 deployment guide supports KVM with its `qcow2` image, which Proxmox can import. Resources: the guide points to the sizing article on the WALLIX support portal; read it once you have a login ([Gaps](Gaps-and-open-items.md), open item 61). Build the second Bastion from the image, not as a clone of the first: replication refuses clones.
4. Re-enable the entries (or add them for the new host), then run `tofu plan`.
5. The application configuration isn't code. Keep notes in the wiki.

The trial length is one month, according to a review site. Confirm with WALLIX.

## Two ways to build it, once decided

The labs layer ([Labs](Labs.md)) can now import appliances from OVAs, so either option is code:

| Option | What you build | What you learn |
|---|---|---|
| Wallix OVAs only | Bastion and Access Manager imported with `make unpack OVA=...` into a `wallix` lab in `config/labs.yml`, with local accounts | The PAM products themselves: targets, authorizations, session recording |
| Keycloak plus the Bastion and Access Manager OVAs | The same appliances, with Keycloak as the identity provider for Access Manager (and, through it, the Bastion), using the `lab` realm and its groups | PAM and federation together: SSO into the access portal, group-based authorizations, MFA from Keycloak |

The second builds on the [Keycloak lab](Keycloak-lab.md). Before choosing, check in the WALLIX 12.x documentation which identity-provider protocols (SAML or OpenID Connect) Access Manager supports, and the appliances' memory needs against the [memory budget](Labs.md#memory-budget). The layout in [Labs](Labs.md#two-labs-one-at-a-time) fits the four appliances at 4 GB each; [Gaps](Gaps-and-open-items.md), open items 60 and 61, say what it costs and what to check.

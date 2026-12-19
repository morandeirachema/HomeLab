# Keycloak lab

Keycloak is the lab's identity provider: one account, with group-based roles, signs you in to Grafana and to Proxmox through OpenID Connect (OIDC). This page sets it up, then gives exercises to learn it hands-on.

## What's in the repo

| Piece | Where | What it does |
|---|---|---|
| Keycloak operator 26.6.4 | `gitops/infrastructure/controllers/keycloak-operator/` | Runs Keycloak from the `Keycloak` and `KeycloakRealmImport` resources |
| Keycloak, 2 instances | `gitops/apps/keycloak/keycloak.yaml` | `https://keycloak.lab.local`, Postgres from CloudNativePG, metrics on (the operator adds a ServiceMonitor) |
| Realm `lab` | `gitops/apps/keycloak/realm-lab.yaml` | Groups `lab-admins` and `lab-viewers`, a `groups` claim, and the `grafana` and `proxmox` clients |
| Client secrets | `gitops/apps/keycloak/secrets.sops.yaml` (`keycloak-client-secrets`) | Put into the realm by the import's placeholders, so no secret is copied out of the admin console |
| Grafana sign-in | `gitops/monitoring/kube-prometheus-stack.yaml` | `lab-admins` → Admin, `lab-viewers` → Viewer, anyone else is refused |
| Proxmox sign-in | `ansible/roles/proxmox_access` | Realm `keycloak`; `lab-admins` → Administrator, `lab-viewers` → PVEAuditor on `/` |

How the pieces fit:

```mermaid
sequenceDiagram
  autonumber
  actor U as You (browser)
  box rgba(110, 86, 207, 0.15) lab.local
    participant G as Grafana<br/>grafana.lab.local
    participant K as Keycloak<br/>keycloak.lab.local/realms/lab
  end
  U->>G: Sign in with Keycloak
  G-->>U: Redirect to Keycloak (client_id=grafana, PKCE challenge)
  U->>K: Username, password (and OTP, exercise 3)
  K-->>U: Redirect back with a one-time code
  U->>G: /login/generic_oauth?code=...
  G->>K: Code + client secret + PKCE verifier (token endpoint)
  K-->>G: ID and access tokens: preferred_username, email, groups
  G->>G: groups to role (role_attribute_path)<br/>lab-admins = Admin, lab-viewers = Viewer, else refused
  G-->>U: Signed in
```

Proxmox works the same way. Its web UI sends the address you opened (for example `https://pve02.lab.local:8006`) as the redirect URL, so the `proxmox` client allows each node's name. Groups arrive as `lab-admins-keycloak`, because Proxmox appends the realm name.

## Setup

Prerequisites: the cluster runs (bootstrap steps 1–5), the Pi-hole resolves `lab.local` (step 7), and the nodes trust the lab CA (step 8, "Host certificates").

1. **Secrets.** Generate two client secrets with `openssl rand -hex 32`. In `gitops/apps/keycloak/secrets.sops.yaml` (from `secrets.example.yaml`), set the first admin's password and both client secrets. Put the same `grafana` value in `grafana-oauth` (`gitops/monitoring/secrets.sops.yaml`), and the `proxmox` value in `ansible/group_vars/proxmox/secrets.sops.yaml` as `pve_oidc_client_secret`. Encrypt all three with SOPS, then list the two gitops files in their `kustomization.yaml`.
2. **Deploy.** Push. Flux applies Keycloak and imports the realm. Check with `kubectl -n keycloak get keycloak,keycloakrealmimport`; both should show `Ready`/`Done`.
3. **Proxmox realm.** `cd ansible && ansible-playbook site.yml --limit proxmox`. `proxmox_access` adds the `keycloak` realm, creates `lab-admins-keycloak` and `lab-viewers-keycloak`, and gives them their roles.
4. **First admin.** Open `https://keycloak.lab.local/admin/` and sign in with the `keycloak-bootstrap-admin` account. That account is temporary by design: create a permanent admin in the `master` realm, sign in with it, then delete the temporary one.
5. **Your user.** In realm `lab`: Users → Create user (username, email, "Email verified" on), set a password under Credentials (not temporary), and add the user to `lab-admins` under Groups.
6. **Try it.** Sign in to `https://grafana.lab.local` with "Sign in with Keycloak", and to Proxmox with realm "keycloak" in the login dialog.

## Exercises

Work through these in order. Each one teaches one Keycloak concept, and you can check the result in the lab.

1. **Groups to roles.** Create a second user in `lab-viewers`. Sign in to Grafana and Proxmox as each user and compare what you can do. Then remove the viewer from every group and sign in again: Grafana refuses (`role_attribute_strict`), and Proxmox signs you in with no permissions.
2. **Read a token.** Clients → `grafana` → Client scopes → Evaluate. Pick a user and look at the generated ID token: find `preferred_username`, `email` and `groups`. Change the `groups` mapper's "Full group path" to on (Clients → `grafana` → Client scopes → `grafana-dedicated`) and see `/lab-admins` appear. This is why Grafana's rule says `lab-admins` with no slash, so set it back.
3. **MFA.** Authentication → Required actions: enable "Configure OTP". On your user, add the required action "Configure OTP", then sign in to Grafana and enrol an authenticator app. Then make OTP mandatory for the realm: duplicate the "browser" flow, set its conditional OTP (2FA) step to Required, and bind the copy as the browser flow.
4. **Sessions and sign-out.** Sign in to Grafana and Proxmox, then open Sessions in the admin console. Sign out of one session, or use "Sign out all active sessions". Grafana's sign-out also ends the Keycloak session (`signout_redirect_url`).
5. **Brute-force protection.** The realm has it on. Fail a password several times, then look at the user's "Temporarily locked" state and unlock it.
6. **Events.** Realm settings → Events: save user events and admin events. Repeat a sign-in and a failed sign-in, then read them under Events. Later, send them to Loki (logs) or watch the Keycloak metrics in Prometheus (`keycloak_` series from the ServiceMonitor).
7. **Realm as code.** The import only creates a missing realm. Change something in `realm-lab.yaml` (for example add a group), and notice it doesn't appear. Export the realm (Realm settings → Action → Partial export) and compare it with the file. To reimport, delete the realm in the console: the operator imports it again.
8. **Next steps.** Add a third client for a new app (for example Uptime Kuma behind an OIDC proxy, or PAM v2 once it supports OIDC), or connect Keycloak to an LDAP directory under User federation.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| "Invalid parameter: redirect_uri" | The URL you opened isn't in the client's redirect URIs (Proxmox by IP, or a missing node name) |
| Grafana: "login.OAuthLogin(NewTransportWithCode)" or a TLS error | Grafana can't reach or trust Keycloak: check that the VMs use the Pi-hole (`dns_servers`) and that `grafana-tls` has `ca.crt` |
| Proxmox: "unable to verify the first certificate" | The node doesn't trust the lab CA yet (`ansible/lab-tls/ca.crt` and `proxmox_base`) |
| Grafana: "Invalid client secret" | `grafana-oauth` and `keycloak-client-secrets` hold different values. Because the realm isn't reimported, fix the secret in the console (Clients → grafana → Credentials) or reimport the realm |
| Proxmox user has no rights | They're in no group, or the group mapper is missing from the token (exercise 2) |

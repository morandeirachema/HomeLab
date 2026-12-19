# One entry point for the labs and their tools, run from the admin laptop or the Mac mini.
# `make` lists the targets. The platform (k3s) has its own steps in docs/Bootstrap-and-deploy.md;
# these targets cover the cluster-wide access objects and the practice labs (docs/Labs.md).
#
# Order for the labs: access -> labs-apply -> gateway -> logs, then per lab (devops, kali...).

TOFU       ?= tofu
LAB        ?= devops
CMD        ?= status
NAME       ?=
RELEASE    ?=
TOKEN_FILE ?= $(HOME)/.config/proxmox-cluster/tofu-api-token
NOTES      ?= $(HOME)/Notes

# The nodes start with Proxmox's self-signed certificates. Once they serve lab-CA ones
# (docs/Bootstrap-and-deploy.md, "Host certificates"), run with PROXMOX_VE_INSECURE=false
# and PROXMOX_VE_CACERT=ansible/lab-tls/ca.crt.
export PROXMOX_VE_INSECURE ?= true

.DEFAULT_GOAL := help
.PHONY: help control brain-vault brain-test tui tui-test labs-check labs-plan-offline access labs-init labs-plan labs-apply token gateway logs devops stack remote unpack kali lab pam

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{ printf "  make %-18s %s\n", $$1, $$2 }'

control: ## SSH names for every inventory host on this machine (~/.ssh/lab.conf); needs no node
	cd ansible && ansible-playbook playbooks/control-node.yml

brain-vault: ## Second brain: create or update the notes folder (NOTES=~/Notes); links the engine from brain/, notes never pushed
	brain/link-vault.sh "$(NOTES)"

brain-test: ## Test the second brain's engine (what CI runs; Apple's python3, like its service)
	cd brain && /usr/bin/python3 -W error -m unittest discover -s _brain/tests

tui: ## Console UI: nodes, labs, guests, apps and these workflows (uv, tui/)
	uv run --project tui --locked python tui/labtui.py

tui-test: ## Test the console UI against a fake Proxmox API (what CI runs)
	uv run --project tui --locked pytest -q tui

labs-check: ## Offline checks for the labs: shellcheck, tofu fmt/validate, every plan-time check, UI tests
	shellcheck scripts/*.sh
	cd tofu/labs && $(TOFU) fmt -check -recursive && $(TOFU) init -backend=false -input=false >/dev/null && $(TOFU) validate
	@$(MAKE) --no-print-directory labs-plan-offline
	@$(MAKE) --no-print-directory tui-test

# tofu validate never reads config/labs.yml: its preconditions (unique VMIDs, vnet names and
# tags, addresses inside their nets...) only run in a plan. This plan runs them with no
# cluster: the state is /dev/null and nothing is refreshed, so the provider makes no API
# call. The endpoint is 192.0.2.1 (TEST-NET-1, RFC 5737) and the token a dummy, never yours.
# offline_check skips only the disk-image files, which CI doesn't have.
labs-plan-offline: ## Plan the labs with no cluster: every OpenTofu check on config/labs.yml and the inventory
	@cd tofu/labs && $(TOFU) init -backend=false -input=false >/dev/null && \
	out=$$(PROXMOX_VE_API_TOKEN='tofu@pve!tofu=offline-check' $(TOFU) plan -no-color \
	  -refresh=false -input=false -lock=false -state=/dev/null \
	  -var offline_check=true -var proxmox_endpoint=https://192.0.2.1:8006/ \
	  -var 'ssh_public_keys=["ssh-ed25519 AAAA offline-check"]') && \
	printf 'labs-plan-offline: %s\n' "$$(printf '%s\n' "$$out" | grep -E '^(Plan|No changes)')"

access: ## Proxmox hosts and cluster-wide access: OpenTofu user, role and token; Keycloak realm
	cd ansible && ansible-playbook site.yml --limit proxmox

labs-init: ## Initialise the labs OpenTofu stack (providers from the lock file)
	cd tofu/labs && $(TOFU) init -input=false

token:
	@test -r $(TOKEN_FILE) || { echo "No API token at $(TOKEN_FILE): run 'make access' first. If the token already exists, make access says how to get the file (docs/Secrets.md)."; exit 1; }

# The lab guests (labgw and the cloud-init VMs) get the public keys loaded in your ssh-agent,
# which OpenTofu also uses to reach the nodes. ssh_public_keys in tofu/labs/terraform.tfvars,
# if set, takes precedence.
AGENT_KEYS = ssh-add -L 2>/dev/null | jq -R -s -c 'split("\n") | map(select(test("^(ssh-|ecdsa-|sk-)")))'
TOFU_LABS = cd tofu/labs && PROXMOX_VE_API_TOKEN="$$(cat $(TOKEN_FILE))" TF_VAR_ssh_public_keys="$$($(AGENT_KEYS))" $(TOFU)

labs-plan: token ## Show what the labs stack would change: SDN, pools, labgw, lab VMs
	$(TOFU_LABS) plan

labs-apply: token ## Build or update the labs: SDN zone and vnets, pools, labgw, lab VMs (created stopped)
	$(TOFU_LABS) apply

gateway: ## Configure the lab gateway (dnsmasq, nftables) after make labs-apply
	cd ansible && ansible-playbook playbooks/lab-gateway.yml

logs: ## Send the nodes', labgw's and the DevOps VMs' journals to Loki (rsyslog to Alloy in k3s)
	cd ansible && ansible-playbook playbooks/log-forward.yml

devops: ## The DevOps lab after its start: updates, practice k3s, Forgejo + runner (credentials in ~/.config/proxmox-cluster/)
	cd ansible && ansible-playbook playbooks/devops.yml

stack: ## Push labs/devops/monitoring-stack to the forge, whose CI deploys it into the practice k3s
	scripts/stack-push.sh

remote: ## Optional: Tailscale on the nodes (export TS_AUTHKEY for the first join)
	cd ansible && ansible-playbook playbooks/remote-access.yml

unpack: ## Unpack and verify an OVA for import: make unpack OVA=~/path/appliance.ova
	@test -n "$(OVA)" || { echo "usage: make unpack OVA=path/to/appliance.ova"; exit 1; }
	scripts/ova-unpack.sh "$(OVA)"

kali: ## Fetch and verify Kali's QEMU image for the cyber range: make kali [RELEASE=2026.2]
	scripts/kali-fetch.sh $(RELEASE)

lab: ## Operate a lab: make lab LAB=devops CMD=status|start|stop|snapshots|snapshot|rollback NAME=...
	scripts/lab-ctl.sh $(LAB) $(CMD) $(NAME)

pam: ## The WALLIX PAM lab in place of k3s-3: make pam CMD=status|start|stop (docs/PAM-lab.md)
	scripts/pam-lab.sh $(CMD)

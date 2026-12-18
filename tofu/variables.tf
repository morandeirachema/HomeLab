variable "pve_endpoint" {
  description = "Proxmox API endpoint, e.g. https://10.10.10.11:8006/"
  type        = string
}

variable "pve_api_token" {
  description = "API token in the form user@realm!tokenid=secret"
  type        = string
  sensitive   = true
}

variable "pve_insecure" {
  description = "Skip TLS verification. Keep false: install a lab-CA certificate on each Proxmox node first (docs/Bootstrap-and-deploy.md)."
  type        = bool
  default     = false
}

variable "template_vmids" {
  description = "VMID of the cloud-init Debian 12 template on each Proxmox node. VMIDs are unique across the cluster and local disks can't be cloned to another node, so each node has its own template."
  type        = map(number)
  default = {
    pve01 = 9001
    pve02 = 9002
    pve03 = 9003
  }
}

variable "datastore" {
  description = "Proxmox datastore for VM disks (local-zfs or local-lvm)"
  type        = string
  default     = "local-lvm"
}

variable "dns_servers" {
  description = "DNS servers for the k3s VMs (cloud-init). Set the Pi-hole address so the VMs and CoreDNS resolve lab.local. Empty: Proxmox passes the host's DNS settings."
  type        = list(string)
  default     = []
}

variable "ssh_public_key" {
  description = "Public key injected via cloud-init"
  type        = string
}

variable "k3s_nodes" {
  description = "k3s server VMs, one per Proxmox node"
  type = map(object({
    pve_node = string
    vmid     = number
    ip       = string
    cores    = number
    memory   = number # MB
    disk_gb  = number
  }))
  # 150 GB: local-path doesn't enforce PVC sizes, so one VM may hold the Prometheus (30 GB),
  # Loki (30 GB), Grafana, Uptime Kuma and Postgres volumes at once, plus the OS, images and etcd.
  # See docs/Architecture.md, "Disk plan".
  default = {
    "k3s-1" = { pve_node = "pve01", vmid = 201, ip = "10.10.20.21", cores = 2, memory = 6144, disk_gb = 150 }
    "k3s-2" = { pve_node = "pve02", vmid = 202, ip = "10.10.20.22", cores = 2, memory = 6144, disk_gb = 150 }
    "k3s-3" = { pve_node = "pve03", vmid = 203, ip = "10.10.20.23", cores = 2, memory = 6144, disk_gb = 150 }
  }
}

variable "wallix_vms" {
  description = "Wallix trial appliances (VM images must be imported from the vendor). Trial length is one month: create these only when the images and licence are ready."
  type = map(object({
    pve_node = string
    vmid     = number
    ip       = string
    cores    = number
    memory   = number
    disk_gb  = number
  }))
  default = {
    # Deferred: Wallix is not on this cluster for now. To re-enable, add entries here.
    # These sizes do not fit on pve03 beside k3s-3 (docs/Gaps-and-open-items.md, items 60 and 61).
    # "wallix-bastion" = { pve_node = "pve03", vmid = 301, ip = "10.10.40.41", cores = 4, memory = 8192, disk_gb = 100 }
    # "wallix-am"      = { pve_node = "pve03", vmid = 302, ip = "10.10.40.42", cores = 2, memory = 4096, disk_gb = 60 }
  }
}

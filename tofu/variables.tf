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

variable "pam_lab_enabled" {
  description = "Create the WALLIX PAM lab's VMs (docs/PAM-lab.md). Off until the images, the Windows ISO and the trial licence are ready."
  type        = bool
  default     = false
}

variable "pam_lab_vms" {
  description = "The WALLIX PAM lab on VLAN 40: two Bastions, two Access Managers and an AD domain controller. Sizes are the vendors' minimums; the layout fits only with k3s-3 stopped (make pam CMD=start does that). ip is set inside each guest, not by OpenTofu."
  type = map(object({
    pve_node = string
    vmid     = number
    ip       = string
    cores    = number
    memory   = number # MB
    disk_gb  = number
    windows  = optional(bool, false) # SATA disk and e1000 NIC: Windows installs without extra drivers
  }))
  # Each pair is split across two nodes. See docs/Labs.md, "Two labs, one at a time".
  # lab-ctl starts in VMID order and stops in reverse: the DC (AD and DNS) first up, last down.
  default = {
    "bastion-1" = { pve_node = "pve01", vmid = 301, ip = "10.10.40.41", cores = 2, memory = 4096, disk_gb = 50 }
    "bastion-2" = { pve_node = "pve03", vmid = 302, ip = "10.10.40.42", cores = 2, memory = 4096, disk_gb = 50 }
    "am-1"      = { pve_node = "pve02", vmid = 303, ip = "10.10.40.43", cores = 2, memory = 4096, disk_gb = 50 }
    "am-2"      = { pve_node = "pve03", vmid = 304, ip = "10.10.40.44", cores = 2, memory = 4096, disk_gb = 50 }
    "ad-dc"     = { pve_node = "pve02", vmid = 300, ip = "10.10.40.45", cores = 2, memory = 2048, disk_gb = 64, windows = true }
  }

  validation {
    condition     = length(distinct([for vm in values(var.pam_lab_vms) : vm.vmid])) == length(var.pam_lab_vms)
    error_message = "Each PAM lab VM needs its own VMID."
  }
}

variable "pam_lab_media" {
  description = "What each PAM lab VM boots from, by VM name, as Proxmox file IDs on that VM's own node: image (a disk to import, e.g. local:import/bastion-12.qcow2) or iso (an installer, e.g. local:iso/windows-server-2025.iso). A VM with neither gets a blank disk. Once Windows is installed, replace iso with installed = true and the ISO can be deleted."
  type = map(object({
    image     = optional(string)
    iso       = optional(string)
    installed = optional(bool, false) # the OS is on the disk: drop iso, and the CD drive goes
  }))
  default = {}

  validation {
    condition     = alltrue([for name in keys(var.pam_lab_media) : contains(keys(var.pam_lab_vms), name)])
    error_message = "pam_lab_media names a VM that isn't in pam_lab_vms."
  }
  validation {
    condition     = alltrue([for m in values(var.pam_lab_media) : m.image == null || m.iso == null])
    error_message = "Give a PAM lab VM an image or an iso, not both."
  }
}

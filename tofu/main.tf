# k3s server VMs: one per node, each built from the Debian 13 cloud image downloaded to its
# own node (a file on local storage is seen by that node only). No hand-made template: the
# image is pinned by checksum in var.k3s_image, and cloud-init's vendor data installs the
# guest agent OpenTofu waits for. The labs stack (tofu/labs) builds its cloud VMs the same way.
locals {
  k3s_image_nodes = toset([for vm in values(var.k3s_nodes) : vm.pve_node])
}

resource "proxmox_download_file" "k3s_image" {
  for_each = local.k3s_image_nodes

  node_name    = each.key
  datastore_id = var.image_datastore
  content_type = "import"
  # Its own name, so this stack and tofu/labs never manage (or delete) the same file.
  file_name          = "k3s-${basename(var.k3s_image.url)}"
  url                = var.k3s_image.url
  checksum           = var.k3s_image.sha512
  checksum_algorithm = "sha512"
}

# The cloud image has no qemu-guest-agent; OpenTofu reads the VMs' addresses through it
# (outputs.tf) and waits for it after creating each VM.
resource "proxmox_virtual_environment_file" "k3s_vendor_data" {
  for_each = local.k3s_image_nodes

  node_name    = each.key
  datastore_id = var.image_datastore
  content_type = "snippets"

  source_raw {
    file_name = "k3s-vendor-data.yaml"
    data      = <<-EOT
      #cloud-config
      package_update: true
      packages:
        - qemu-guest-agent
      runcmd:
        - [systemctl, start, qemu-guest-agent]
    EOT
  }
}

resource "proxmox_virtual_environment_vm" "k3s" {
  for_each = var.k3s_nodes

  name        = each.key
  node_name   = each.value.pve_node
  vm_id       = each.value.vmid
  description = "k3s server, ${each.value.ip} on VLAN 20. Debian 13 cloud image with cloud-init. Managed by tofu/main.tf."
  tags        = ["k3s", each.key, "terraform"] # each.key lets scripts/lab-ctl.sh stop k3s-3 alone
  on_boot     = true
  # A changed setting that needs a reboot (cloud-init DNS, for one) would otherwise reboot all
  # three servers in the same apply and lose etcd quorum. Reboot them one at a time yourself
  # (lab-ctl or the Proxmox UI, waiting for each node to be Ready).
  reboot_after_update = false

  lifecycle {
    # Power is not OpenTofu's after creation: make pam stops k3s-3 for the PAM lab, and an
    # apply meanwhile must not start it next to the lab (on_boot still starts it at boot).
    # The image only seeds the disk at creation: a newer k3s_image must not replace a running
    # server (and all three at once would lose etcd). It applies to VMs created afterwards.
    ignore_changes = [started, disk[0].import_from]
  }

  operating_system {
    type = "l26"
  }

  cpu {
    cores = each.value.cores
    type  = "host"
  }

  memory {
    dedicated = each.value.memory
  }

  disk {
    datastore_id = var.datastore
    interface    = "scsi0"
    import_from  = proxmox_download_file.k3s_image[each.value.pve_node].id
    size         = each.value.disk_gb
    discard      = "on"
    ssd          = true
  }

  network_device {
    bridge  = "vmbr0"
    vlan_id = 20
  }

  agent {
    enabled = true
  }

  initialization {
    datastore_id        = var.datastore
    vendor_data_file_id = proxmox_virtual_environment_file.k3s_vendor_data[each.value.pve_node].id
    dynamic "dns" {
      for_each = length(var.dns_servers) > 0 ? [1] : []
      content {
        domain  = "lab.local"
        servers = var.dns_servers
      }
    }
    ip_config {
      ipv4 {
        address = "${each.value.ip}/24"
        gateway = "10.10.20.1"
      }
    }
    user_account {
      username = "debian"
      keys     = [var.ssh_public_key]
    }
  }
}

# The WALLIX PAM lab (docs/PAM-lab.md), created only with pam_lab_enabled. Tagged "lab"
# and "pam": make pam starts and stops it (stopping k3s-3 first); make lab LAB=pam only
# snapshots it and shows its status.
# Each VM boots the image or installer named in pam_lab_media; one with neither has a
# blank disk. Build each Bastion from the image or ISO, never as a clone of the other:
# WALLIX's database replication refuses cloned VMs.
locals {
  pam_lab = { for name, vm in var.pam_lab_vms : name => merge(vm, {
    image     = try(var.pam_lab_media[name].image, null)
    iso       = try(var.pam_lab_media[name].iso, null)
    installed = try(var.pam_lab_media[name].installed, false)
    disk      = vm.windows ? "sata0" : "scsi0"
  }) if var.pam_lab_enabled }
}

resource "proxmox_virtual_environment_vm" "pam_lab" {
  for_each = local.pam_lab

  name            = each.key
  node_name       = each.value.pve_node
  vm_id           = each.value.vmid
  description     = "WALLIX PAM lab, ${each.value.ip} on VLAN 40 (set inside the guest). Managed by tofu/main.tf."
  tags            = ["lab", "pam", "terraform"]
  on_boot         = false # make pam CMD=start
  started         = false
  stop_on_destroy = true
  scsi_hardware   = "virtio-scsi-single"
  boot_order      = concat([each.value.disk], each.value.iso != null ? ["ide2"] : [])

  operating_system {
    type = each.value.windows ? "win11" : "l26" # win11 covers Windows Server 2022 and 2025
  }

  cpu {
    cores = each.value.cores
    type  = "host"
  }

  memory {
    dedicated = each.value.memory
  }

  disk {
    datastore_id = var.datastore
    interface    = each.value.disk
    import_from  = each.value.image
    size         = each.value.disk_gb
    discard      = "on"
    ssd          = true
  }

  dynamic "cdrom" {
    for_each = each.value.iso != null ? [each.value.iso] : []
    content {
      file_id   = cdrom.value
      interface = "ide2"
    }
  }

  network_device {
    bridge  = "vmbr0"
    vlan_id = 40
    model   = each.value.windows ? "e1000" : "virtio"
  }

  agent {
    enabled = false # enable only if the guest runs qemu-guest-agent
  }

  lifecycle {
    ignore_changes = [started] # lab-ctl starts and stops these

    precondition {
      condition     = !each.value.windows || each.value.iso != null || each.value.installed
      error_message = "${each.key}: a Windows VM needs an installer: set pam_lab_media[\"${each.key}\"].iso (or installed = true once Windows is in)."
    }
  }
}

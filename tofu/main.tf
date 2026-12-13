# k3s server VMs: one per node, cloned from a cloud-init template.
resource "proxmox_virtual_environment_vm" "k3s" {
  for_each = var.k3s_nodes

  name      = each.key
  node_name = each.value.pve_node
  vm_id     = each.value.vmid
  tags      = ["k3s", "terraform"]
  on_boot   = true

  clone {
    vm_id     = var.template_vmids[each.value.pve_node]
    node_name = each.value.pve_node
    full      = true
  }

  lifecycle {
    precondition {
      condition     = contains(keys(var.template_vmids), each.value.pve_node)
      error_message = "No template VMID for ${each.value.pve_node}: add it to template_vmids (one template per node)."
    }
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
    datastore_id = var.datastore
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

# Wallix trial appliances. Created as blank VMs with a disk of the right size.
# To boot the vendor image, import its disk (qm importdisk or the provider's
# import_from) and point scsi0 at it. Until then the VM has no bootable OS.
resource "proxmox_virtual_environment_vm" "wallix" {
  for_each = var.wallix_vms

  name      = each.key
  node_name = each.value.pve_node
  vm_id     = each.value.vmid
  tags      = ["wallix", "pam-lab", "terraform"]
  on_boot   = false # start manually during the lab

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
    size         = each.value.disk_gb
    discard      = "on"
    ssd          = true
  }

  network_device {
    bridge  = "vmbr0"
    vlan_id = 40
  }

  operating_system {
    type = "l26"
  }

  agent {
    enabled = false # enable only if the vendor appliance supports qemu-guest-agent
  }
}

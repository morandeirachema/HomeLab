# Plan-only tests with a mocked Proxmox provider: no API calls, safe in CI.
# Run with: cd tofu && tofu test
mock_provider "proxmox" {
  # The VM checks that import_from and vendor_data_file_id look like Proxmox file IDs,
  # so the mocks return IDs of that form instead of random strings.
  mock_resource "proxmox_download_file" {
    defaults = {
      id = "local:import/k3s-debian-13-genericcloud-amd64.qcow2"
    }
  }
  mock_resource "proxmox_virtual_environment_file" {
    defaults = {
      id = "local:snippets/k3s-vendor-data.yaml"
    }
  }
}

variables {
  pve_endpoint   = "https://10.10.10.11:8006/"
  pve_api_token  = "tofu@pve!tofu=test"
  ssh_public_key = "ssh-ed25519 AAAA test"
}

run "each_vm_builds_from_the_image_on_its_own_node" {
  command = plan

  # Fixed expectations, not values derived from the same variables as the code: each VM runs
  # on its own node, and each node gets its own copy of the image and of the vendor data
  # (a file on local storage is seen by its own node only).
  assert {
    condition = alltrue([
      for name, node in { "k3s-1" = "pve01", "k3s-2" = "pve02", "k3s-3" = "pve03" } :
      proxmox_virtual_environment_vm.k3s[name].node_name == node &&
      proxmox_download_file.k3s_image[node].node_name == node &&
      proxmox_virtual_environment_file.k3s_vendor_data[node].node_name == node
    ])
    error_message = "Every k3s VM must run on its own node, with the image and the vendor data on that node (k3s-1/pve01, k3s-2/pve02, k3s-3/pve03)."
  }

  assert {
    condition = alltrue([for f in proxmox_download_file.k3s_image : (
      f.content_type == "import" && f.checksum_algorithm == "sha512" && f.checksum != "" &&
      startswith(f.file_name, "k3s-") && strcontains(f.url, "debian-13-genericcloud")
    )])
    error_message = "The image must be Debian 13 genericcloud, checked by sha512, under a k3s- name of its own (tofu/labs manages its own copy)."
  }

  assert {
    condition     = alltrue([for f in proxmox_virtual_environment_file.k3s_vendor_data : strcontains(f.source_raw[0].data, "qemu-guest-agent")])
    error_message = "The vendor data must install qemu-guest-agent: OpenTofu waits for it."
  }

  assert {
    condition     = alltrue([for vm in proxmox_virtual_environment_vm.k3s : vm.agent[0].enabled])
    error_message = "The k3s VMs keep the guest agent on (outputs.tf reads their addresses through it)."
  }

  assert {
    condition     = alltrue([for vm in proxmox_virtual_environment_vm.k3s : vm.memory[0].dedicated == 6144])
    error_message = "k3s VMs should have 6144 MB."
  }

  assert {
    condition     = alltrue([for vm in proxmox_virtual_environment_vm.k3s : length(vm.initialization[0].dns) == 0])
    error_message = "No dns block when dns_servers is empty (Proxmox passes the host's DNS)."
  }
}

run "dns_servers_are_passed_to_cloud_init" {
  command = plan

  variables {
    dns_servers = ["192.0.2.53"]
  }

  assert {
    condition     = proxmox_virtual_environment_vm.k3s["k3s-1"].initialization[0].dns[0].servers == tolist(["192.0.2.53"])
    error_message = "dns_servers should reach the VM's cloud-init."
  }
}

run "the_pam_lab_is_off_by_default" {
  command = plan

  assert {
    condition     = length(proxmox_virtual_environment_vm.pam_lab) == 0
    error_message = "No PAM lab VM without pam_lab_enabled."
  }
}

run "the_pam_lab_splits_each_pair_and_builds_the_dc_for_windows" {
  command = plan

  variables {
    pam_lab_enabled = true
    pam_lab_media = {
      "bastion-1" = { image = "local:import/bastion.qcow2" }
      "ad-dc"     = { iso = "local:iso/windows-server.iso" }
    }
  }

  assert {
    condition     = length(proxmox_virtual_environment_vm.pam_lab) == 5
    error_message = "The PAM lab has two Bastions, two Access Managers and a DC."
  }

  assert {
    condition = (
      proxmox_virtual_environment_vm.pam_lab["bastion-1"].node_name != proxmox_virtual_environment_vm.pam_lab["bastion-2"].node_name &&
      proxmox_virtual_environment_vm.pam_lab["am-1"].node_name != proxmox_virtual_environment_vm.pam_lab["am-2"].node_name
    )
    error_message = "Each Bastion and Access Manager pair must sit on two nodes."
  }

  assert {
    condition     = alltrue([for vm in proxmox_virtual_environment_vm.pam_lab : vm.network_device[0].vlan_id == 40 && contains(vm.tags, "pam")])
    error_message = "PAM lab VMs go on VLAN 40 with the pam tag (lab-ctl finds them by it)."
  }

  assert {
    condition     = proxmox_virtual_environment_vm.pam_lab["bastion-1"].disk[0].import_from == "local:import/bastion.qcow2"
    error_message = "bastion-1 should import its image."
  }

  assert {
    condition = (
      proxmox_virtual_environment_vm.pam_lab["ad-dc"].disk[0].interface == "sata0" &&
      proxmox_virtual_environment_vm.pam_lab["ad-dc"].network_device[0].model == "e1000" &&
      proxmox_virtual_environment_vm.pam_lab["ad-dc"].cdrom[0].file_id == "local:iso/windows-server.iso"
    )
    error_message = "The DC needs a SATA disk, an e1000 NIC and the installer ISO."
  }
}

run "a_windows_vm_without_an_installer_is_refused" {
  command = plan

  variables {
    pam_lab_enabled = true
  }

  expect_failures = [proxmox_virtual_environment_vm.pam_lab["ad-dc"]]
}

run "an_image_and_an_iso_together_are_refused" {
  command = plan

  variables {
    pam_lab_media = {
      "bastion-1" = { image = "local:import/a.qcow2", iso = "local:iso/b.iso" }
    }
  }

  expect_failures = [var.pam_lab_media]
}

run "k3s_vms_carry_their_own_name_as_a_tag" {
  command = plan

  assert {
    condition     = contains(proxmox_virtual_environment_vm.k3s["k3s-3"].tags, "k3s-3")
    error_message = "k3s-3 needs its name as a tag, so make pam can stop it alone."
  }
}

run "an_installed_dc_needs_no_iso_and_boots_first" {
  command = plan

  variables {
    pam_lab_enabled = true
    pam_lab_media = {
      "ad-dc" = { installed = true }
    }
  }

  assert {
    condition     = length(proxmox_virtual_environment_vm.pam_lab["ad-dc"].cdrom) == 0
    error_message = "An installed DC keeps no CD drive, so its ISO can be deleted."
  }

  assert {
    condition     = alltrue([for name, vm in proxmox_virtual_environment_vm.pam_lab : name == "ad-dc" || vm.vm_id > proxmox_virtual_environment_vm.pam_lab["ad-dc"].vm_id])
    error_message = "The DC must have the lowest VMID: lab-ctl starts in VMID order."
  }
}

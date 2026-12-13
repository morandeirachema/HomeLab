# Plan-only tests with a mocked Proxmox provider: no API calls, safe in CI.
# Run with: cd tofu && tofu test
mock_provider "proxmox" {}

variables {
  pve_endpoint   = "https://10.10.10.11:8006/"
  pve_api_token  = "tofu@pve!tofu=test"
  ssh_public_key = "ssh-ed25519 AAAA test"
}

run "each_vm_clones_the_template_on_its_own_node" {
  command = plan

  assert {
    condition = alltrue([
      for name, vm in proxmox_virtual_environment_vm.k3s :
      vm.clone[0].node_name == vm.node_name && vm.clone[0].vm_id == var.template_vmids[vm.node_name]
    ])
    error_message = "Every k3s VM must clone the template that lives on its own node."
  }

  assert {
    condition     = proxmox_virtual_environment_vm.k3s["k3s-2"].clone[0].vm_id == 9002
    error_message = "k3s-2 (pve02) should clone template 9002."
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

run "a_node_without_a_template_is_refused" {
  command = plan

  variables {
    template_vmids = {
      pve01 = 9001
      pve02 = 9002
    }
  }

  expect_failures = [proxmox_virtual_environment_vm.k3s]
}

output "k3s_ips" {
  value = { for k, v in proxmox_virtual_environment_vm.k3s : k => v.ipv4_addresses }
}

output "wallix_vmids" {
  value = { for k, v in proxmox_virtual_environment_vm.wallix : k => v.vm_id }
}

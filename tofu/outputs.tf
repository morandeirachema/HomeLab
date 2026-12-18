output "k3s_ips" {
  value = { for k, v in proxmox_virtual_environment_vm.k3s : k => v.ipv4_addresses }
}

output "pam_lab_vmids" {
  value = { for k, v in proxmox_virtual_environment_vm.pam_lab : k => v.vm_id }
}

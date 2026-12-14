output "sdn" {
  description = "The lab zone and its vnets."
  value = {
    zone  = local.lab.sdn.zone
    type  = local.lab.sdn.type
    vnets = { for id, v in proxmox_sdn_vnet.lab : id => v.tag }
  }
}

output "gateway" {
  description = "The lab gateway container; configure it next with ansible/playbooks/lab-gateway.yml."
  value = {
    vmid   = proxmox_virtual_environment_container.gateway.vm_id
    node   = local.lab.gateway.node
    lan_ip = local.gateway_lan_ip
    nets   = { for i, n in local.gateway_nets : "eth${i}" => "${n.vnet} ${n.address}" }
  }
}

# Each 16 GB node already gives 6 GB to its k3s VM (tofu/), which leaves about 8 GB for
# labs. This is what config/labs.yml gives them, per node: the gateway runs all the time,
# each lab only while it is started.
output "guest_memory_mb" {
  description = "Guest memory per node from config/labs.yml, in MB: the always-on gateway, then each lab while it runs."
  value = {
    for node in sort(keys(local.nodes)) : node => merge(
      {
        infra = node == local.lab.gateway.node ? proxmox_virtual_environment_container.gateway.memory[0].dedicated : 0
      },
      { for lab_name, lab in local.lab.labs : lab_name => sum(concat([0], [for vm in lab.vms : vm.memory if vm.node == node])) },
    )
  }
}

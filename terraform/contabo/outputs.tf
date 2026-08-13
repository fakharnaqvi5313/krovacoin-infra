output "seed_node_ips" {
  description = "node-key -> public IPv4, for feeding into ansible/inventory/hosts.yml"
  value = {
    for key, instance in contabo_instance.seed :
    key => instance.ip_config[0].v4[0].ip
  }
}

output "seed_node_regions" {
  value = { for key, instance in contabo_instance.seed : key => instance.region }
}

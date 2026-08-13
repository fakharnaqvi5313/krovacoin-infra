# 6 seed nodes across 3 regions (2 per region by default), pinned to Contabo's real
# contabo_secret (type "ssh") + contabo_instance resources -- their exact attribute names below
# were confirmed against the actual provider schema (`terraform providers schema -json`), not
# guessed from docs.

resource "contabo_secret" "ssh_key" {
  name  = "krovacoin-seed-fleet"
  type  = "ssh"
  value = var.ssh_public_key
}

locals {
  # Flattens {region_key => region_code} x node_count_per_region into one map, e.g.
  # {"eu_central-1" => "EU", "eu_central-2" => "EU", "us_central-1" => "US-central", ...} --
  # 6 entries total at the default node_count_per_region = 2 across 3 regions.
  nodes = merge([
    for region_key, region_code in var.regions : {
      for i in range(var.node_count_per_region) :
      "${region_key}-${i + 1}" => region_code
    }
  ]...)
}

resource "contabo_instance" "seed" {
  for_each = local.nodes

  display_name = "krovacoin-seed-${each.key}"
  region       = each.value
  product_id   = var.product_id
  image_id     = var.image_id
  period       = 1 # monthly billing
  ssh_keys     = [contabo_secret.ssh_key.id]

  # Minimal -- hostname + confirming Python is present for Ansible to actually connect
  # (Ubuntu 24.04 ships it, but this makes the assumption explicit rather than implicit).
  # Hardening, krovad itself, and everything else is Ansible's job (see ../../ansible/), not
  # cloud-init's -- keeping the provisioning split matches the master plan's own "Terraform +
  # cloud-init [for bootstrap]" framing without duplicating what Ansible already owns.
  user_data = templatefile("${path.module}/cloud-init.yaml.tftpl", {
    hostname = "krovacoin-seed-${each.key}"
  })
}

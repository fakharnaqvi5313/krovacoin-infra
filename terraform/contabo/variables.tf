variable "contabo_client_id" {
  type      = string
  sensitive = true
}
variable "contabo_client_secret" {
  type      = string
  sensitive = true
}
variable "contabo_api_user" {
  type      = string
  sensitive = true
}
variable "contabo_api_password" {
  type      = string
  sensitive = true
}

variable "ssh_public_key" {
  type        = string
  description = "Public key installed on every seed node -- the matching private key is what ansible/inventory.yml's ansible_user connects with. Generate a dedicated key for this fleet rather than reusing krovacoin_vps."
}

# Contabo's region codes and product IDs come from your own account's control panel / API
# (they vary by what's actually in stock and change over time) -- these three placeholders are
# NOT verified against a live account, unlike the resource schema below, which was. Confirm the
# real values via `contabo_instance` data sources or the control panel before a real `apply`.
variable "regions" {
  type        = map(string)
  description = "3 Contabo region codes -> a short label, one per pair of seed nodes."
  default = {
    eu_central = "EU"      # Contabo's EU region code as of this module's writing
    us_central = "US-central"
    asia_east  = "SIN"     # Singapore
  }
}

variable "product_id" {
  type        = string
  description = "Contabo VPS product/plan ID (e.g. a small \"Cloud VPS\" SKU) -- confirm the current code in your account before applying; this module doesn't hardcode a guess."
}

variable "image_id" {
  type        = string
  description = "Contabo OS image ID for Ubuntu 24.04 LTS -- confirm via the contabo_image data source or control panel before applying."
}

variable "node_count_per_region" {
  type    = number
  default = 2
}

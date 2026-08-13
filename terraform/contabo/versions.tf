terraform {
  required_version = ">= 1.5.0"
  required_providers {
    contabo = {
      source  = "contabo/contabo"
      # Pinned to the exact version this module was written and validated against
      # (`terraform providers schema -json` was inspected directly to confirm resource/attribute
      # names below, rather than guessed) -- bump deliberately, not implicitly.
      version = "0.1.44"
    }
  }
}

# Contabo's provider authenticates via OAuth2 client credentials (client_id/client_secret) plus
# your account's API user/password -- issued from the Contabo customer control panel, not an API
# key in the usual sense. Set via CONTABO_* environment variables or a terraform.tfvars (gitignored,
# see terraform.tfvars.example) -- never hardcode credentials in a .tf file.
provider "contabo" {
  oauth2_client_id     = var.contabo_client_id
  oauth2_client_secret = var.contabo_client_secret
  oauth2_user          = var.contabo_api_user
  oauth2_pass          = var.contabo_api_password
}

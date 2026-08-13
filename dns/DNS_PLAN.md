# DNS plan for krovacoin.com

Per the master plan: `www, explorer, wallet, api, seed1..seed6, dnsseed`. Status below is a real
`dig @8.8.8.8` snapshot (not aspirational) as of this doc's writing.

## Live today

| Hostname | Points to | Status |
|---|---|---|
| `krovacoin.com` | `169.58.129.247` | Live, HTTPS (Let's Encrypt, nginx) |
| `www.krovacoin.com` | CNAME -> `krovacoin.com` | Live, HTTPS |
| `explorer.krovacoin.com` | `169.58.129.247` | Live, HTTPS |
| `wallet.krovacoin.com` | `169.58.129.247` | Live, HTTPS |
| `wallet-api.krovacoin.com` | `169.58.129.247` | Live, HTTPS |

All five currently point at the single shared VPS. This repo's `app_host` Ansible group models
that box as-is; splitting explorer/website/wallet-api onto dedicated hosts later doesn't require
changing any of these records, just repointing them.

## Not yet live -- this repo's job to make real

| Hostname | Should point to | Depends on |
|---|---|---|
| `api.krovacoin.com` | `169.58.129.247` (or wherever `explorer-stack` ends up) | Nothing blocking -- this is genuinely just a missing A record. Intended as the public-facing alias for the explorer's REST API (`/api/v1/*`, including the CMC/CoinGecko-style circulating-supply endpoint) distinct from `wallet-api.krovacoin.com`, which is wallet-specific. Add it whenever convenient; no code change needed. |
| `seed1.krovacoin.com` .. `seed6.krovacoin.com` | Each seed node's public IPv4, once provisioned | `terraform/contabo` actually being applied. Until then these are placeholders in `ansible/inventory/hosts.example.yml` (`203.0.113.x`, RFC 5737 TEST-NET-3 -- deliberately non-routable so nobody mistakes them for real). |
| `dnsseed.krovacoin.com` | The dnsseed host's public IPv4 | Same -- `ansible/roles/dnsseed` needs a host to run on first. |

## A record for `seed1..6` vs. delegating `dnsseed` as an NS record

Two real options for how DNS seeding actually resolves once nodes exist:

1. **Plain A record for `dnsseed.krovacoin.com`** pointing at the one host running the
   `dnsseed` role, which itself answers DNS queries on port 53 (what this repo's `dnsseed` role
   actually sets up). Simple, one box, no registrar-level NS delegation needed. **This is what
   this repo builds by default.**
2. **NS delegation**: krovacoin.com's registrar delegates the `dnsseed.krovacoin.com` zone
   itself to that host's IP via an NS + glue A record, letting it answer for
   `*.dnsseed.krovacoin.com` more flexibly. More standard for a "real" production DNS seed but
   needs registrar-level changes this repo can't make for you -- worth doing once the seed fleet
   is real and this stops being a single point of failure, not before.

## Applying this plan

Once `terraform/contabo` has been applied and `terraform output -json seed_node_ips` has real
IPs:
1. Add the 6 `seedN.krovacoin.com` A records + 1 `dnsseed.krovacoin.com` A record at your
   registrar/DNS host, pointing at the corresponding IPs.
2. Add `api.krovacoin.com` -> `169.58.129.247` (or the app host's current IP) whenever -- no
   dependency on the seed fleet.
3. Re-run the `dig @8.8.8.8` checks above and update this table's status column to match.

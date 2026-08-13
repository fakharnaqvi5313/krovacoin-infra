# Backup & restore runbook

## What's actually irreplaceable today, honestly

As of this doc's writing, **nothing in production holds real funds**. Every non-mainnet network
(testnet, regtest) redirects every premine allocation to a single, publicly-documented test key
(`GetEffectiveScriptPubKeyHex()` in `krovacoin-core/src/consensus/premine.cpp`, key recorded in
`krovacoin-core/TESTNET.md`) -- losing that changes nothing, since it's deliberately public.
Mainnet's own `chainparams.cpp` still has placeholder allocation addresses (see
`KEY_CEREMONY.md` for closing that gap). So today's actual backup priorities are about **saving
re-work**, not preventing catastrophic, irreversible loss -- that changes the moment real mainnet
keys exist, at which point section 3 below becomes the most important thing in this repo.

## 1. Explorer Postgres (`krova_explorer` db)

**Not critical in the strict sense** -- the indexer can fully rebuild this from `krovad` via RPC
from genesis. A backup saves re-indexing time, nothing more.

- `pg_dump` nightly via cron on the host running Postgres, retained 7 days locally + pushed to
  offsite object storage (Contabo Object Storage, since the fleet is already there -- see
  `terraform/contabo`, or any S3-compatible target).
- Restore drill: `pg_restore` into a fresh `krova_explorer` db, point a throwaway `indexer`
  container at it with the real RPC creds, confirm `getblockcount` from `krova-cli` and the
  indexer's own tip height agree within a few blocks.

## 2. nginx configs + TLS certificates

**Low risk today, and getting lower.** Let's Encrypt certs auto-renew and can be freely
re-issued (a few minutes of downtime at worst). nginx vhost configs are being migrated into this
repo's Ansible templates as roles are written (`app_host` group) -- once that's complete, "nginx
config backup" is just "this git repo," not a separate concern.

## 3. Real mainnet allocation keys (once they exist -- see `KEY_CEREMONY.md`)

**This is the one that matters.** Once the key ceremony produces real private keys for the six
genesis allocations (25.2B Staking Rewards Pool, 14.4B Treasury, 7.2B Team, 10.8B Community,
10.8B Public Sale, 3.6B Reserve), losing them means losing the ability to ever move those funds
-- there is no recovery path, by design (that's what non-custodial means).

- Never stored on any networked machine, ever -- not this repo, not the VPS, not a password
  manager synced to the cloud. `KEY_CEREMONY.md` covers generation; this section covers what
  happens after.
- Shamir's Secret Sharing (or an equivalent m-of-n scheme) splitting each allocation's seed
  across multiple trusted custodians in different physical locations, such that no single
  custodian (or single disaster) can reconstruct or permanently lose a key.
- Each custodian's share stored on paper/metal backup (not digital media -- avoids bit rot and
  malware exposure alike), in a fireproof/waterproof safe or safe-deposit box.
- **Restore drill, done once at ceremony time and re-verified periodically**: reconstruct one
  low-stakes test allocation's key from its shares on an air-gapped machine, confirm it derives
  the exact address already recorded in `chainparams.cpp`, then securely wipe the reconstruction
  machine. Proves the shares actually work *before* they're the only copy that matters.

## 4. This repo, and the application repos

Already backed up in the only sense that matters for source code: pushed to GitHub
(`fakharnaqvi5313/krovacoin`, `krovacoin-explorer`, `krovacoin-website`,
`-krovacoin-web-wallet`, and this repo itself). No separate backup process needed beyond "push
regularly," which is already this project's standing practice.

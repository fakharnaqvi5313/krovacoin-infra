# krovacoin-infra

Infrastructure-as-code for the KrovaCoin network (Project 7 of the master plan): seed node
provisioning, hardened node config, monitoring, DNS plan, and operational runbooks.

**Status**: written and validated, **not yet applied**. No real seed nodes have been provisioned
-- this repo is the ready-to-run plan for when that happens, not a record of it having happened.
The one real box in production today (`169.58.129.247`, running the explorer/website/wallet-api)
predates this repo and isn't managed by it yet.

## Layout

- `terraform/contabo/` -- provisions 6 seed-node VPS instances across 3 Contabo regions.
- `ansible/` -- configures and hardens hosts, deploys services. Roles:
  - `common_hardening` -- ufw, fail2ban, unattended-upgrades, non-root service user, SSH hardening.
  - `krovad_node` -- native (non-containerized) krovad, systemd-managed, seed-node-tuned config.
  - `dnsseed` -- the standard Bitcoin-family DNS seed crawler (sipa/bitcoin-seeder), built against
    KrovaCoin's own network params.
  - `explorer_stack` -- deploys postgres + indexer + explorer web + wallet-api from
    krovacoin-explorer's own `docker-compose.vps.yml` (that one file already covers all four --
    wallet-api's build context is a sibling `../krovacoin-web-wallet/api`, so this role clones
    both repos as siblings rather than trying to split wallet-api into its own role).
  - `website_stack` -- builds/runs krovacoin-website's own Dockerfile, `--build-arg
    EXPLORER_URL=...` (this repo fixed a real bug found in that Dockerfile: it never actually
    declared that ARG, so prerendered pages silently baked in a fallback URL regardless of what
    `docker run -e` was given -- see the Dockerfile's own comment).
  - Both wrap existing, already-working Dockerfiles/compose files rather than reimplementing
    deploy logic that already exists.
  - `monitoring` -- node_exporter everywhere, a custom `krovad_exporter` on krovad nodes,
    Prometheus + Grafana on the monitoring host.
- `monitoring/krovad_exporter/` -- krovad has no native Prometheus support; this ~100-line Python
  script polls its RPC and exposes chain height, peer count, staking status, and superblock payout
  info as metrics.
- `monitoring/grafana-dashboards/` -- the dashboard the master plan calls for, pre-wired to
  `krovad_exporter`'s metric names.
- `dns/DNS_PLAN.md` -- every hostname the network needs, current status, and what it should point
  to.
- `runbooks/` -- `BACKUP.md` (what to back up, how, and a tested restore drill) and
  `KEY_CEREMONY.md` (the actual process behind every "TBD pending key ceremony" placeholder in
  `krovacoin-core`'s `premine.cpp`/`chainparams.cpp`).

## Why native krovad, Dockerized everything else

`krovacoin-explorer/docker-compose.vps.yml` already commits to this split -- its `indexer`
service uses `network_mode: host` specifically to reach a *native* krovad process on the same
box. This repo extends that same model across the seed fleet rather than introducing a second,
inconsistent deployment approach for the daemon itself.

## Using this repo

```bash
cd ansible
ansible-galaxy collection install -r requirements.yml
cp inventory/hosts.example.yml inventory/hosts.yml   # fill in real IPs once nodes exist
ansible-playbook --syntax-check playbooks/site.yml
ansible-playbook playbooks/harden.yml --limit seed_nodes
```

```bash
cd terraform/contabo
cp terraform.tfvars.example terraform.tfvars   # fill in your Contabo API credentials
terraform init
terraform plan   # review before ever running `apply`
```

Secrets (RPC passwords, DB credentials) are meant to live in an Ansible Vault file, never
committed in plaintext -- unlike some of the current VPS's `.conf` files, which predate this
repo and still have plaintext RPC passwords sitting in `krovacoin.conf`.

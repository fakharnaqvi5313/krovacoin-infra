#!/usr/bin/env python3
"""
Prometheus exporter for krovad. krovad has no native Prometheus support (confirmed: nothing in
krovacoin-core mentions Prometheus/metrics anywhere), so this polls its JSON-RPC interface on a
fixed interval and re-exposes the four things the master plan names: chain height, peer count,
stake weight, and superblock payout tracking -- plus a couple of meta-metrics (RPC reachability,
scrape duration) that make the dashboard actually trustworthy rather than silently stale.

Config via env vars: RPC_HOST, RPC_PORT, RPC_USER, RPC_PASSWORD, POLL_INTERVAL_SECONDS (default
15, matching krovad's own 15s time-slot length), LISTEN_PORT (default 9273).
"""

import os
import time
import requests
from prometheus_client import start_http_server, Gauge

RPC_HOST = os.environ.get("RPC_HOST", "127.0.0.1")
RPC_PORT = os.environ["RPC_PORT"]
RPC_USER = os.environ["RPC_USER"]
RPC_PASSWORD = os.environ["RPC_PASSWORD"]
POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", "15"))
LISTEN_PORT = int(os.environ.get("LISTEN_PORT", "9273"))

RPC_URL = f"http://{RPC_HOST}:{RPC_PORT}/"

block_height = Gauge("krovad_block_height", "Current best block height")
peer_count = Gauge("krovad_peer_count", "Number of connected peers")
staking_status = Gauge("krovad_staking_status", "1 if actively staking, 0 otherwise")
staking_balance_krov = Gauge("krovad_staking_balance_krov", "Wallet's stakeable balance, in KROV")
stakeable_coins = Gauge("krovad_stakeable_coins", "Number of UTXOs eligible for staking")
# Directly tracks the exact symptom investigated during this project's staking-stall bug fix --
# a healthy node's lastattempt_age should stay small; a stuck one grows unboundedly.
last_attempt_age_seconds = Gauge("krovad_last_attempt_age_seconds", "Seconds since the last stake attempt")
last_attempt_tries = Gauge("krovad_last_attempt_tries", "Coins tried in the last stake attempt")
is_superblock_height = Gauge("krovad_is_superblock_height", "1 if the current height is a superblock height")
superblock_scheduled_payout_krov = Gauge(
    "krovad_superblock_scheduled_payout_krov", "Scheduled Staking Rewards Pool payout at the current height, in KROV"
)
rpc_up = Gauge("krovad_rpc_up", "1 if the last scrape reached krovad successfully, 0 otherwise")
scrape_duration_seconds = Gauge("krovad_scrape_duration_seconds", "How long the last scrape took")


def rpc_call(method, params=None):
    response = requests.post(
        RPC_URL,
        json={"jsonrpc": "1.0", "id": "krovad_exporter", "method": method, "params": params or []},
        auth=(RPC_USER, RPC_PASSWORD),
        timeout=10,
    )
    response.raise_for_status()
    body = response.json()
    if body.get("error"):
        raise RuntimeError(f"{method} RPC error: {body['error']}")
    return body["result"]


def scrape_once():
    start = time.monotonic()
    try:
        chain_info = rpc_call("getblockchaininfo")
        height = chain_info["blocks"]
        block_height.set(height)

        peers = rpc_call("getpeerinfo")
        peer_count.set(len(peers))

        try:
            staking = rpc_call("getstakingstatus")
            staking_status.set(1 if staking.get("staking_status") else 0)
            staking_balance_krov.set(float(staking.get("stakingbalance", 0)))
            stakeable_coins.set(int(staking.get("stakeablecoins", 0)))
            # lastattempt_age is seconds-since-epoch minus 0, not seconds-since-attempt, until the
            # very first stake attempt ever happens (confirmed against a live node) -- it reads as
            # a huge (~1.7 billion) number on a brand new node, not a bug in this exporter. Once
            # staking has attempted at least once it behaves as a normal small "age" value, which
            # is what actually matters for alerting (a healthy node's age should stay small; the
            # staking-stall bug this project fixed showed up as this growing unboundedly).
            last_attempt_age_seconds.set(float(staking.get("lastattempt_age", 0)))
            last_attempt_tries.set(int(staking.get("lastattempt_tries", 0)))
        except (RuntimeError, requests.HTTPError):
            # Wallet disabled (e.g. seed nodes run -disablewallet) -- confirmed live: krovad
            # doesn't just error, it unregisters wallet RPCs entirely, so this comes back as a
            # transport-level HTTP 404 (raised by raise_for_status(), not a JSON-RPC error body,
            # which is why RuntimeError alone isn't enough to catch it). No staking metrics to
            # report here -- not a reason to mark the whole scrape as failed below.
            pass

        superblock = rpc_call("getsuperblockinfo", [height])
        is_superblock_height.set(1 if superblock.get("isSuperblockHeight") else 0)
        superblock_scheduled_payout_krov.set(float(superblock.get("scheduledPayout", 0)))

        rpc_up.set(1)
    except Exception as exc:  # noqa: BLE001 -- an exporter must never crash on a bad scrape
        print(f"krovad_exporter: scrape failed: {exc}")
        rpc_up.set(0)
    finally:
        scrape_duration_seconds.set(time.monotonic() - start)


def main():
    start_http_server(LISTEN_PORT)
    print(f"krovad_exporter listening on :{LISTEN_PORT}, polling {RPC_URL} every {POLL_INTERVAL_SECONDS}s")
    while True:
        scrape_once()
        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()

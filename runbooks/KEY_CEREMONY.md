# Mainnet key ceremony runbook

## The gap this closes

`krovacoin-core/src/consensus/premine.h`'s `vPremineAllocations[]` table currently has six
real-looking, hardcoded mainnet P2PKH scripts:

```cpp
{ "StakingRewardsPool",  25200000000LL * COIN, "76a914d5799b311c94188c9c4b5271f9735666dba138e188ac" },
{ "EcosystemTreasury",   14400000000LL * COIN, "76a9147a5acc292eaee02a8ff3192c3875ccd960e0896388ac" },
{ "TeamFounders",         7200000000LL * COIN, "76a914a6d1abf6015c6291b3a4d988a8f07401fe6c490388ac" },
{ "Community",           10800000000LL * COIN, "76a914e6f6a25cc877f18211e2c546e6618857b3eab0f188ac" },
{ "PublicSaleLiquidity", 10800000000LL * COIN, "76a914611f57de4233c92f95a4310c57ffef8347b9ba6c88ac" },
// + Reserve
```

These are **not ceremony-verified**. The `StakingRewardsPool` entry's pubkey hash
(`d5799b311c94188c9c4b5271f9735666dba138e1`) traces directly to the same ad-hoc key used to
bootstrap the VPS's regtest chain during development (`y...` testnet address, same hash, matched
against a live block during this project's own staking-fix work) -- meaning nobody has a
recorded, secured private key for these addresses in a form that would survive mainnet actually
launching. This runbook is the process that replaces them with real, ceremony-generated
addresses before genesis, and never has this problem again for whoever's private key ends up
controlling 72B KROV.

## Who needs to be involved

Multiple people, in person, on the day -- not one person alone with a laptop. The whole point of
a ceremony is that no single person's compromise, mistake, or bad-faith action can result in a
lost or stolen allocation. At minimum: whoever's ultimately accountable for the project, plus
enough independent witnesses that a Shamir-shared secret (see `BACKUP.md` §3) genuinely can't be
reconstructed by fewer people than the threshold requires.

## Process

1. **Air-gapped machine.** A computer that has never touched the internet and never will after
   this -- freshly wiped, offline OS install, no wifi/bluetooth hardware if it can be physically
   removed or disabled. `krova-cli`/`krova-qt` (already built by this project, `krovacoin-core`)
   runs fine fully offline for key generation; it doesn't need network access to derive keys or
   addresses.
2. **Generate six independent BIP39 mnemonics**, one per allocation (`StakingRewardsPool`,
   `EcosystemTreasury`, `TeamFounders`, `Community`, `PublicSaleLiquidity`, `Reserve`) -- entropy
   from the OS's own CSPRNG on the air-gapped machine, witnessed by everyone present. Independent
   mnemonics, not one master seed split into six derivation paths -- a compromise of one
   allocation's key must never expose another's.
3. **Derive the mainnet P2PKH address** for each, using mainnet's real chainparams (address
   prefix 45 = `K...`, per `chainparams.cpp`) -- confirm the derived address with more than one
   independent tool/person before recording it (e.g. cross-check `krova-cli`'s derivation
   against an independent BIP39/BIP32 implementation), since a transcription error here is
   exactly the kind of mistake a ceremony exists to catch.
4. **Record only the public address** in `krovacoin-core/src/consensus/premine.h`'s
   `vPremineAllocations[]` table, replacing the current placeholder `scriptPubKeyHex` values --
   this is a normal, reviewable code change, since it contains no secret material.
5. **Split each mnemonic** via Shamir's Secret Sharing (or equivalent) across custodians per
   `BACKUP.md` §3 -- never write a complete mnemonic down in one place after this step.
6. **Verify before trusting**: build `krovacoin-core` with the updated addresses, run the actual
   premine/genesis construction logic (`GetPremineOutputs()`, `CheckPremineCoinbase()`) against a
   regtest or testnet fork that otherwise mirrors real mainnet chainparams, and confirm the
   resulting block 1 coinbase matches expectations exactly -- amounts, addresses, and the
   `AssertPremineTotal()`-style consensus check (`GetPremineTotal() == 72e9 * COIN`) all passing
   -- before this is anywhere near a real mainnet genesis run.
7. **Securely wipe the air-gapped machine** once all shares are distributed and the verification
   in step 6 has passed. Nothing from this ceremony should exist in recoverable form outside the
   distributed shares themselves.

## What this runbook deliberately does not cover

- The **legal gate** referenced throughout this project's launch plan (counsel review before any
  real allocation goes live) -- a separate, non-technical precondition to actually using these
  keys for a real mainnet launch, not something this technical runbook can satisfy.
- **Cold-staking delegation** of the Staking Rewards Pool's own key, or any operational use of
  these keys after the ceremony -- this runbook covers generation and secure storage only.

# Coherent generated net takeover, 2026-10-02

The shared image and `dummy.ko`/`veth.ko` had mismatched vermagic, so the prior dummy fixture stopped before provider load. A limited `bzImage drivers/net/dummy.ko drivers/net/veth.ko` rebuild from the clean kernel checkout produced matching `7.1.8-00216-g4f7c21d9b5fb` image and modules. The two unchanged-source generated packages were rebuilt against that image's BTF. Raw build, BTF and package logs: `results/m3-net-coherent-20261002/`.

In real KVM, the stock verifier admitted both fresh packages. The existing live dummy and veth oracles each passed traffic during source takeover, absent-provider fault fallback, return to native and detach. Dummy recorded 20 packets, one fault rollback and 22 component entries; veth recorded 23 packets, one fault rollback and six component entries. Raw guest logs and per-target table: `results/m3-net-coherent-20261002/{dummy-live,veth-live}/guest.log` and `coverage-v3-live-net.tsv`. The generated-only live count remains 5/19 (null/zero/full/dummy/veth); the broader source-derived count remains 6/19 with null_blk.

Incremental cost for dummy and veth in this step: zero new effects, zero arch headers, zero driver-specific code. Arena compat, where used, supplies isolation rather than verification; verifier admission above was on the stock kernel verifier.

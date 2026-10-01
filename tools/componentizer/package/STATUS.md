# Ops-table package generator, 2026-10-01

- `generate.py` resolves planner slots (or source initializers omitted from P's selected cut) against pinned-kernel BTF and route IDs. It emits frame wrappers and method masks; `seal.py` emits the ELF, effect IDs/names, policy and admission record.
- Real 4-vCPU KVM, stock verifier: `results/package-generator-20261001/{char,dummy}-kvm-fresh/guest.log` and `veth-kvm/guest.log`. Null, zero, full, dummy and veth pass live takeover, fault rollback and native return. Arena compat provides isolation, not verification.
- `build.py` now compiles unchanged source, lowers effects, probes individual route methods, links and seals with no old source build script. Exact generated packages pass the three KVM fixtures: `results/package-generator-20261001/build-{char,dummy,veth}-kvm/guest.log` (five earlier targets). Veth mask is `0x92` (xmit, MAC, iflink). `veth_get_stats64` is excluded after the net effect pass aborts; raw log is under `build-veth/methods/veth_get_stats64/effects.log`.
- Next: integrate generated package builds into M3's batch runner, rerun all candidates and record retained/new pass counts.

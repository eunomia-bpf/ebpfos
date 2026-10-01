# Ops-table package generator, 2026-10-01

- `generate.py` resolves planner slots (or source initializers omitted from P's selected cut) against pinned-kernel BTF and route IDs. It emits frame wrappers and method masks; `seal.py` emits the ELF, effect IDs/names, policy and admission record.
- Real 4-vCPU KVM, stock verifier: `results/package-generator-20261001/{char,dummy}-kvm-fresh/guest.log` and `veth-kvm/guest.log`. Null, zero, full, dummy and veth pass live takeover, fault rollback and native return. Arena compat provides isolation, not verification.
- These runs still linked method IR emitted by the older source build scripts. Next: make source compilation/lowering/extraction part of the generator, then rerun M3's batch using that path exclusively.

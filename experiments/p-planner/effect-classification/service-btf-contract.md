# Native service BTF evidence in the planner contract (2026-10-02)

The planner now carries same-image native BTF and static set8 results in
`native_btf_evidence` on all 57 local and 57 combined proposed L1 service
imports. Every coarse BTF ABI matches its consumer LLVM signature, while
every native FUNC ID is absent from the planner image's resolved static set8
symbols. The existing same-build C declaration evidence remains alongside
these fields.

The contract was regenerated from the saved in-Kbuild records, matching
`vmlinux`, object DWARF, and service audit reports. Removing only the 114 new
maps yields the previous parsed contract; all eight previously committed
generated planner tables are byte identical. Raw comparison and generator
output are under `results/p-service-btf-contract-20261002/`.

This does not claim that a registered L1 binding exists, that a module cannot
register a kfunc later, or that a verifier would admit a call. No guest run
was made.

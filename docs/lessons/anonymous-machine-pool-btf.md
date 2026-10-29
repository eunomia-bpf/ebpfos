# Anonymous machine constants need complete data descriptions

LLVM can turn address-insignificant constants into anonymous machine tables.
The resulting BPF ELF can have an empty BTF DATASEC and two read-only sections
with the same name but different sizes. Libbpf can load their bytes without
retaining a usable map BTF description. AOT export then refuses the map
address even though its contents are immutable.

A3 reproduced this with the actual `bpf_int_jit_compile` export. The pool
preparer now describes an otherwise untyped allocation as a byte array of
its real size, preserving existing BTF type IDs. Duplicate allocations get
separate section names and descriptions. Instruction bytes, relocation
targets and data bytes remain unchanged. The existing source permission to
copy constants still applies; named storage with meaningful identity and
mutable storage receive no new copying permission.

The host pool controls and the complete retained export-failure class pass
KVM. These are load/export diagnostics, not a whole-image execution result.
The original failure and reproduction remain under
`results/aotall-a3/trusted-cfg-class-export/` and
`results/aotall-a3/machine-pool-reproduction/`; the class result is
[retained separately](../../experiments/aot/a3/machine-pool-results.csv).

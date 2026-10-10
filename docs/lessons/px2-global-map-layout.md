# Separate globals did not form the assumed userspace structure

The first setup of the [live-value call prototype](../../experiments/proto/call-live-values/README.md)
loaded all ten BPF entries in stock Linux KVM, then stopped at the first result
check. The harness treated three separate globals as a structure in declaration
order: `values`, `touched`, `result`. The emitted ELF instead placed `touched`
at byte 0, `values` at byte 8, and `result` at byte 136. Matching the map's
144-byte size did not establish those field offsets. This was a harness layout
error, not a compiler/verifier rejection or an arithmetic result.

Raw failed setup: `results/proto-call-live-values-20261010/`, including the
ELF symbol table, successful load evidence, and absence of a completed timing
record. The corrected fixture and harness use one C structure from a shared
header. Its stock KVM run checked all 1,010 timed results; raw:
`results/proto-call-live-values-shared-20261010/`.

Independent globals have an emitted section layout, not an implied aggregate
ABI. Read actual ELF/BTF offsets or use a declared shared structure for a
prototype's map value. This complements [storage extent matching](btf-storage-extent.md):
both offsets and sizes matter. The matching-layout requirement remains in
[design.md](../design.md), and honest result attribution in
[AGENTS.md](../../AGENTS.md).

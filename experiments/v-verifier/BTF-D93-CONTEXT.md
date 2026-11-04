# Preserve exact native argument identity, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic C++ entry rule adds **five stock admissions**, with no losses,
on the frozen matching d93 cohort: **148 compiled / 12 accepted → 148/17**.
Four gains have field-reading source bodies; `inode_just_drop` is empty in
this configuration. No composed execution is demonstrated.

The stock global-call contract resolves native struct pointers by name.
The [alias trial](BTF-NATIVE-ALIASES.md) shows that duplicate complete native
record names remain ambiguous even when their graphs agree. The
[original context trial](BTF-NATIVE-CONTEXT.md) retained exact argument
identity but gained no admissions on an image lacking its L1 result services.

The d93 image has those services. The C++ entry emitter now selects the
existing checked native-context ABI when a native struct-pointer parameter
has multiple same-name records, including CO-RE flavors. The native FUNC and
parameter index retain the exact native type ID. The actual export becomes
the context root; LLVM inlines its forwarding wrapper, and reachable source
bodies are genuinely private and checked from their caller context. Their
source operations and types are retained. The type pass's graph checks and
native-name uniqueness guards remain unchanged.

There is no falsely static public export or unverified callable wrapper.
All sixty candidate context entries have only `ebpfos_program` as
BTF_FUNC_GLOBAL; retained source bodies are static. The final C++ entry
validator accepts their actual context contracts. Scalar and pointer result
channels are preserved; results are not discarded to pass a load. No kernel,
native BTF, checker, limit or bytecode changes. Python only orchestrates,
reports and tests; no removed generator was restored or invoked.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-d93-context-20261005.tar.xz](../../results/v-btf-d93-context-20261005.tar.xz), [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz), [results/v-btf-context-20261005.tar.xz](../../results/v-btf-context-20261005.tar.xz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-d93-context).

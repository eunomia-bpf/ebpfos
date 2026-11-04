# Enclosing-record read recovery, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The experimental C++ LLVM pass `4273e859` recovers 38 enclosing-record
read addresses in 14 residual container roots. Fresh stock KVM still accepts
**22/790 built functions**: **zero new roots move past load**. First-failure
classes (a)/(b)/(c) change **135/43/590 → 126/43/599**. Ten first container
errors clear, revealing other failures. This is diagnostic progress with
**zero admission or composed gain**; the default compiler recipe is unchanged.

`ebpfos-btf-container-reads` consumes source LLVM debug types and the matching
image's BTF through libbpf. It matches complete enclosing records while
allowing nested source forward declarations, retains qualifiers and type
tags, and rejects ambiguous native parents. Duplicate child BTF IDs require
equal full native storage graphs. A local source pointer view must refer to
a real embedded, by-value struct at the recovered constant displacement.
Pointer fields, unions and arrays do not establish an enclosing relationship.

LLVM optimization sometimes represents the view only as a debug expression.
The pass uses LLVM's expression and address APIs, including full-width
pointer/integer conversions. It excludes narrowing, variable displacement,
fragments and dereferencing expressions. The actual `mount` and
`anon_vma_chain` conversions both recover a **−32** parent-base displacement.
The previous linkage report's zero-offset mount description is corrected.

For an eligible scalar or pointer load of at most eight bytes, the pass
calls the existing stock `bpf_rdonly_cast` on the enclosing base and uses
the recovered field address only for that load. The original byte address
is preserved. Existing valid child reads, raw comparisons, returned and
stored values, stores and atomics are left intact. Conflicting enclosing
views are skipped. There is no new trusted, writable or per-CPU authority,
kernel change, checker change, budget change or post-codegen rewriting.
The checker still rejects resulting untrusted pointer uses where required.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-enclosing-6531-20261006.tar.gz](../../results/v-enclosing-6531-20261006.tar.gz), [results/v-container-6531-20261006.tar.gz](../../results/v-container-6531-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-enclosing-reads).

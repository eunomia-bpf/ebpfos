# Continuations for nested loops and read-only pointer walks

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`p-loop-steps` now falls back to a graph split when the existing single-loop
lowering cannot describe a root. Every natural-loop backedge spends one shared
64-backedge budget. On a yield, the compiled function saves a header ordinal
and live LLVM values in the existing L1 frame (at most 64 bytes). Re-entry
resumes the original header. Source exit predicates, side effects, prelude
snapshots and the native final return remain intact. The entry publishes its
native result only after completion. Derivable bounds retain numeric iterators.

The pass plans all headers before mutation and repairs SSA after installing all
resume edges. A full-width SSA budget preserves the stock verifier's scalar
range through spills; an initial 32-bit stack counter still received an
infinite-loop rejection. Both diagnostics are retained.

Loaded pointer snapshots require current native BTF pointee metadata, offset
zero, address space zero and recursively read-only uses. Resume uses stock
`bpf_rdonly_cast`: an untrusted read-only BTF view, with no write/trusted-pointer
or acquired-reference authority. Stack storage, opaque calls, resource scopes,
irreducible CFGs, multiple latches and oversized frames remain unsupported.
The existing single-loop path continues to reconstruct affine argument pointers.

PAUSE is lifted by LLVM MC opcode into an empty side-effecting compiler memory
barrier. It is a spin hint with no architectural state change, not a fence or
an opaque KOperation. Streams containing other instructions, prefixes, data or
section switches are left alone. The former exact `kop_pause` rule is removed;
its ready template is retained as a native regression fixture.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/r-unified-636e-providers-20261005.tar.gz](../../results/r-unified-636e-providers-20261005.tar.gz), [results/p-loop-live-20261006.tar.gz](../../results/p-loop-live-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#loop-graph-steps).

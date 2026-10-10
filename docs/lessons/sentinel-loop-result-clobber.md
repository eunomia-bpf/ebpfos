# A sentinel-loop countdown overwrote the lookup result

A generated counted loop can stay within a map and still return the wrong value if its countdown shares a live result register. A matcher for a byte sequence the backend no longer emits provides no protection.

## What happened

On 2026-09-16 [commit 7276ba07](https://github.com/eunomia-bpf/ebpfos/commit/7276ba07) records rejection at offset 4096 of a 4096-byte map. Its previous 18-instruction rewrite matched no emitted body and reused r6 for both result and countdown. The replacement matched the actual 16-instruction body and used r9. Historical four-vCPU output: `results/upstream-jit-sentinel-bound-kvm-20260916/`; the next rejection was unbounded map-pointer arithmetic at instruction 16078, so this was no whole-program admission.

## Root cause

The transformation depended on stale instruction layout and failed to preserve register liveness (the commit identifies both defects).

## Options and trade-offs

An arbitrary iteration cap is cheap but changes lookup behavior. A counted sentinel walk is faithful only with the actual table extent, terminator convention and independent live registers. Expressing that relation in LLVM avoids brittle byte matching but costs compiler work and still needs stock admission. The old repair has no established performance benefit.

## Decision and rule location

[AGENTS.md safety invariant](../../AGENTS.md) and [design Compilation/P4](../design.md) require faithful LLVM compilation and unchanged stock verification. The private successor route is retired; this record does not authorize restoring its packer or placement service.

## Notice it early

Test hits at the first and final records, exhaustion, interior nulls and the returned value; inspect the emitted body rather than a hand-written model alone.

## Current LLVM repair

The 2026-10-10 ACPI regression now uses a source-level rule: require a complete immutable array, row-zero origin, unit stride and the mandatory next-row byte test; find the first real zero in its initializer; keep the cursor tied to the same scalar row. Interior terminators stop at their original position, and a missing terminator supplies no bound. LLVM CodeExtractor outlines a nested read-only exit predicate with its original exits and no output slots; stores remain in the caller. This restores focused independent admission of `acpi_pnp_match`, while later `strlen` still rejects the complete load. The generic constructor/matcher/effect control matches 4,096 separate native/eBPF KVM pairs. Whole-image credit awaits WK. [Report and CSV](../../experiments/v-verifier/ACPI-REGRESSION-20261010.md); raw `results/v-acpi-regression-20261010.tar.gz`. The old bytecode mechanism above remains retired.

# A relocation outside a function still changed its opcode

A relocation can begin before an assembly function and write across its first instruction. Checking only whether the relocation starts inside the function falsely treats mutable bytes as a fixed return instruction. [11968123](https://github.com/eunomia-bpf/ebpfos/commit/11968123)

## What happened

The 2026-10-05 MC pass recognized sized executable `void(void)` functions starting with RET64 and followed only by unreachable INT3 padding. Its first relocation check tested the relocation's starting offset. The regression in [11968123](https://github.com/eunomia-bpf/ebpfos/commit/11968123) placed an eight-byte prefix before a return function, then an `R_X86_64_64` relocation four bytes into that prefix. Its eight-byte write overlapped the return even though its start preceded the function. The old pass incorrectly materialized a return body.

The repair checked write intervals using x86-64 ELF relocation widths and kept unknown or non-data relocation effects unsupported. The host suite executed two return effects and retained sixteen unsupported/mutable cases. On the complete canonical input, old and corrected passes produced byte-identical IR; the completed frozen 990-root round remained **763 compiled /21 admitted /21 bound /20 exercised**, with zero measured gain. Raw: `results/i-module-asm-20261005.tar.gz` and its exact-object archive. The overlap repair itself supplied host evidence, not an independently repeated KVM round. [I Steps 41–42](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

The revised [module-assembly recovery](../history/data/i-module-asm-20261005.tar.gz.md) joins the unchanged paired stages with their actual execution scope. Clearing `__static_call_return` exposes `asm_exc_alignment_check` as the next unavailable import, with no root gaining completed extraction. The [measured scope](../history/data/i-module-asm-20261005.tar.gz.measured-scope.csv) keeps both arms at 763 compiled, 21 admitted/bound and 20 exercised. Later [per-provider observations](../history/data/i-module-asm-20261005.tar.gz.composition.csv) include zero fallback calls and an unexercised tracefs_d_revalidate, with totals 4,606 versus 4,385 from different workload windows. Those call totals are no runtime speed comparison. Failed debug-definition construction and unsupported standalone test-run attempts stay in the [attempt records](../history/data/i-module-asm-20261005.tar.gz.attempts.csv); successful standalone definition execution belongs to the separate validation archive. This is scoped historical native-coexistence execution, not a current closure-admission or eBPF-boot result. Keeping exact relocation effects costs decoder work and preserves Linux behavior; aggregate zero gain does not justify ignoring an observed overlapping write.

## Root cause

The compiler checked point membership instead of intersection between the relocation write and the decoded function extent. This was separate from MC silently ignoring explicit `.reloc` directives: here a recorded relocation was present but its affected bytes were misclassified. [11968123](https://github.com/eunomia-bpf/ebpfos/commit/11968123), [explicit relocation lesson](explicit-relocations.md)

## Options and trade-offs

Refusing every assembly unit containing relocations is simple but blocks unrelated fixed functions. Checking exact known write extents preserves more Linux bodies with modest ABI-specific effort. Guessing unknown widths risks silently changing execution; implementing relocation and patch semantics is more work and must preserve mutable behavior. A safe fixed-return exclusion changes no verifier rule, but recognizing a return alone does not close the caller's other dependencies. The unchanged canonical counts demonstrate that limit. [I Steps 41–42](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## Decision and rule location

The historical compiler refused overlapping and unknown effects. Today's [design](../../docs/design.md) requires source-faithful instruction and non-text-section interpretation, with no object or bytecode repair. Exact fixed instruction decoding remains useful; complete patchable-section and dependency coverage remains open. [Implementation plan](../../docs/implementation.md)

## Notice it early

Place a relocation before the symbol whose write crosses the symbol boundary; also test a non-overlapping control and an unknown relocation. Compare complete emitted inputs before attributing a cohort delta. These are the observed regression and paired controls. [11968123](https://github.com/eunomia-bpf/ebpfos/commit/11968123), [I Step 41](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

# MC per-CPU scalar load (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The cut-mode pinned 1,031-root control compiled 868 functions and admitted 146
with the stock verifier. Preflight marked 94 roots `unmapped_x86_operation`, but
without preflight only 54 of those still stop at inline assembly after entry
optimization. Of the 70 actual inline-asm failures, 40 have one of eight
`MOV8rm`, `MOV16rm`, `MOV32rm`, or `MOV64rm` `%gs` source forms in their own
body. The form-level counts are nonexclusive: 40 affected roots is their union.

The P lifter binds the register output and indirect memory input from their
constraints, expands the template, and accepts only a single parsed X86 MC
`MOV*rm` with the bound registers, zero displacement, and a GS segment
override. The pointer must resolve to a named per-CPU global or a GEP rooted
there. It calls BPF helper 154 with that BTF per-CPU symbol and emits a volatile
scalar load. This also permits reading the `this_cpu_off` per-CPU scalar;
subsequent address arithmetic still faces the stock verifier. Runtime-loaded
and unknown pointers, other segments, sections, and other opcodes remain asm.

`test_asm_gs_load.py` compiles the original templates and lifted IR natively
and compares 100,000 seeded values each for 8, 16, 32, 64, and
`this_cpu_off` 64 bit loads. Negative pointer and FS cases remain unlifted;
the positive IR emits BPF ELF. `test_asm_lifter.py` also passes. The MC probe
accepts form IDs 291, 292, 293, 697, 710, 758, 819, and 857, with 293
source sites across the whole image. It uses a synthetic named per-CPU symbol
at form preflight; the production pass repeats pointer provenance checks at
each site.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/p-asm-lifter-20261004/gs-load/target-cut/`, `results/p-asm-lifter-20261004/gs-load/canonical-cut/`, `results/p-asm-lifter-20261004/gs-load/opcode-residue.tsv`.

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#gs-load).

# Scalarized fixed-array rows

| Generic compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain bounds for integer-only global rows addressed through constant byte offsets, and complete scalar-cell atomic RMWs; preserve every memory operation | Scoped Linux **0**: IDT record and bitmap bounds repaired, then input-array extent rejects. WK containing-run delta pending | 4,096 separate native/eBPF KVM pairs, zero differences across six words; row writes and bitmap old/new words observed through compiled exports |

Completed WK `132432` reports +38 admissions and zero admission losses;
its frozen compiler predates this rule.
The remaining offset cluster selected core `idt_setup_from_table` (814).
Baseline stock rejects an unbounded signed row offset; row-only lowering
reaches the bitmap rejection; final lowering reaches
`mem_size=24 off=24 size=4` on the input's second record. No Linux execution
or admission gain is claimed. Other inspected rows involve per-CPU offsets,
a variable transfer or a nested live-pointer array; their contracts stay held.

The extended existing array control independently verifies eleven exports
(12 loaded functions including the entry), 1,214 processed instructions.
Host diagnostics match 654 pairs, retain 34 exclusions, repeat stability,
native preservation and defined wrapping record accesses. The first generic
run selects the wrong verifier name and executes zero BPF cases; corrected
execution and that failure are both retained.

LLVM 18.1.3/BPF v3; canonical stock/native Linux 7.1.8 #10, separate eBPF
execution on #108. Verifier rules and budgets unchanged; no pointer or write
contract added. [Key CSV](SCALARIZED-ARRAY-ROWS-20261010.csv). Raw:
`results/v-offset-next-20261010.tar.gz` (hash, size and audit in CSV).
Canonical IR/BTF/images remain referenced in place; WK alone runs the image.

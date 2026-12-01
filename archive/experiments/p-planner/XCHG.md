# MC XCHG memory lift (2026-10-04)

The pinned per-function cut has two roots with `xchgq ${0:q}, $1`:
`__flush_smp_call_function_queue` and `delayed_vfree_work`. LLVM X86 MC
decodes both as `XCHG64rm`. The new lifter binds the tied register input,
indirect output and matching indirect input, requires the asm memory
`elementtype` to match the exchanged value, and checks the MCInst's opcode,
registers, displacement and segment. It emits a sequentially consistent
LLVM `atomicrmw xchg`; X86 memory XCHG is implicitly atomic. A 32-bit
integer form uses the same rule. Metadata sections remain with U's pass.

The native differential fixture compares the original asm and lifted IR on
100,000 seeded inputs each for pointer, 64-bit integer with and without
LOCK, and 32-bit integer values. It also checks mismatched memory, pointee
type, GS segment and
section-bearing forms remain asm. BPF ELF codegen succeeds for the lifted
fixtures; XADD, CMPXCHG and general MC lifter regressions pass.

The two-root matching-image four-vCPU KVM run changes compiled **0→2** and
stock admitted **0→0**. Both P opcode sites lift. The newly compiled
`__flush_smp_call_function_queue` fails at libbpf open and
`delayed_vfree_work` fails stock verification on an invalid scalar memory
access to a generated absolute address. These are observed next barriers,
not admissions. Raw: `results/p-asm-lifter-20261004/xchg/target-typed/`.

Full pinned cohort: `results/p-asm-lifter-20261004/xchg/canonical-cut/`.
All 1,031 IDs have coverage; all nine KVM batches exited 0 with exactly one
`F_GUEST_END` each.

| Pinned cut result | Prior ADD32mi run | XCHG run | Attributable to XCHG |
| --- | ---: | ---: | ---: |
| BPF compiled | 881 | 882 | +2 |
| Stock admitted | 146 | 159 | 0 |
| Unmapped inline asm roots | 56 | 54 | -2 |

The two newly compiled objects are the XCHG roots above. `up_read` loses
codegen independently when LLVM 18's BPF assembly printer crashes; it has
no XCHG. Thus the raw compiled change is +1. The 13 new admissions are
byte-identical BPF objects in both runs. Previously each failed with `map is
exclusively owned by another BPF program`; the new run has zero such guest
diagnostics versus 24 before. They are a concurrent loader gain from U's
arena preparation unmap (`archive/experiments/u-imports/MAP-LEASE.md`), not an XCHG
gain. Invalid-access first failures move 72→80 because previously gated
objects reach later verifier checks and `delayed_vfree_work` now reaches its
invalid scalar pointer. The latest separate composed route remains 25
providers / 21 exercised; it was not rerun, and neither XCHG root was
admitted. Arena compatibility provides isolation, not verification.

The prior emitted-opcode residue is
`results/p-asm-lifter-20261004/gs-load/opcode-residue.tsv`.
This step clears its `XCHG64rm` row (2 sites / 2 roots → 0); the earlier
ADD32mi step cleared its four-root ADD32 row. Current unlifted root count is
54. CLI, STI and PUSHF are workstream Q's control/flag forms; four SHR32 roots
carry runtime metadata sections and remain with U's section pass.

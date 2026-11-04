# Overflow flags and signed command ordinal promotion

**Question:** Does Linux's `-fno-strict-overflow` change the signed ordinal's
pointer progress and stock verification cost? The [previous prototype](../bpf-loop-paired-ordinal-signedness/README.md)
used default flags; the pinned [kernel Makefile](../../../../../../kernel/Makefile) adds
this option at line 1140.

**Setup:** Six entries use identical signed-int ordinal source: default flags
`d31/d32/d33`, option enabled `k31/k32/k33`. They capture a 64-bit count masked
by 255, return zero for zero/above-bound counts, make an odd first visit, then
count down two-visit groups. Indices 0–32 and final increments at most 33 never
overflow or go negative. Only entry compilation options change, for BPF and
separate native builds; eight recurrence bodies and the C++ libbpf harness stay
fixed. This tests one kernel option, not full Kbuild or a Linux work bound.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables`, unrolling disabled.
One one-vCPU, 4-GiB KVM guest boots the canonical image in place with stock
verifier/JIT/budgets unchanged. Every valid count runs four command patterns,
recurrence counts 0/112 and dominant targets 0/7. An independent single-step
oracle emits counts 0–255; above-bound returns are not executed. Each BPF case
restores its map, attaches raw `sys_enter`, calls `getpid`, detaches and compares
sum, final observed value and unchanged inputs/count/commands. These snapshots
do not prove intermediate writes, faults, concurrency or Linux behavior. Untimed.

**Result:** Guest: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC
2026 x86_64`. All six [stock loads](admission.csv) admit:

| Entry flags | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|---:|---:|
| default | 31 | 623,470 | 17,461 | 759 | 43 |
| no strict overflow | 31 | 648,293 | 16,702 | 662 | 45 |
| default | 32 | 701,573 | 20,124 | 730 | 48 |
| no strict overflow | 32 | 815,268 | 20,335 | 702 | 48 |
| default | 33 | 701,573 | 20,124 | 730 | 48 |
| no strict overflow | 33 | 815,268 | 20,335 | 702 | 48 |

Limit: 1,000,000; `mark_read=0`. [Enabling the option](proof-delta.csv) adds
24,823 processed instructions at 31 and 113,695 at 32/33; total states change
by -759/+211, peaks by -97/-28. Default controls reproduce the previous signed
result. Successful logs contain only 178-byte statistics, no detailed pruning
explanation. All [3,168 BPF](checks.csv) and [3,168 native](native-checks.csv)
checks match the [4,096-case oracle](oracle.csv); zero/one counts each have
96 checks per backend. [Execution](execution.csv), [inputs](inputs.csv),
[permutations](permutations.csv) and [commands](walks.csv) retain coverage.

| Generated code | default | `-fno-strict-overflow` |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 1,240 / 155 / 148 | 1,312 / 164 / 156 |
| Entry branches / direct call sites | 29 / 24 | 29 / 24 |
| Loaded slots / JIT bytes | 747 / 4,276 | 756 / 4,313 |
| Entry JIT bytes / compiler frame bytes | 732 / 16 | 769 / 16 |
| Static BPF stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes / branches / direct call sites | 657 / 27 / 24 | 641 / 27 / 24 |

[ELF](elf.csv), [functions](functions.csv), [JIT](jit-entries.csv), [stack](stack.csv)
and [native text](native-functions.csv): eight shared bodies retain zero-byte
frames; three eight-target dispatches keep their order.

[Loop code](loop-code.csv) shows three frontend `add nsw i32` additions become
plain additions. Default ordinal PHIs promote to i64 and BPF advances a pointer
one byte ahead, loading offsets -1/0. With the option, PHIs stay i32, both group
indices are sign-extended, and BPF advances scalar `w9`, shifts left/arithmetic
right by 32 and adds the map base for each address. Optimized `inbounds` GEPs
fall from nine to zero. Both retain 64-bit countdowns and spills at -8/-16.
Addressing and layout change together; no single LLVM pass or pruning cause is
isolated. Within each form only guard bytes 76/84 differ versus bound 32 and
relocations agree; [between forms text/relocations differ](code.csv).
[IR](ir.csv)/[frontend](frontend.csv) retain unchanged dispatch structure.

A report parser removed less-than operands with the trailing label. Restricting
removal to one symbol repairs it. [Regression data](parser-regression.csv) retains
malformed/corrected guards; comparing both parsers preserves encoded text and
relocations. Original output and the malformed parser/report remain.

**What it teaches:** Signed ordinal promotion depended on the arithmetic
options. This kernel flag grows BPF/JIT text and processed work, shrinks native
text by 16 bytes and keeps the frame. Lower peaks need not mean less processed
work. No generic rewrite, speedup or WK gain. Next question: does a 64-bit
ordinal restore pointer progress while keeping this flag?

**Data/raw:** `results/proto-bpf-loop-paired-overflow-flags-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover the KVM run and
host correction. Compressed sources, compiler/KVM output, stock logs, public
dumps and work remain, including `kernel-overflow-flags.txt.gz`,
`loop-code.json-truncated-guard.gz` and `inspect-loops.py-truncated-guard.gz`.
Byte-exact archived uncompressed work retires only after analysis/extracts are
pushed. No canonical IR/BTF/image copy, kernel/product edit, bytecode rewrite
or whole-image batch; WK's helper transports only this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/run.py --out results/proto-bpf-loop-paired-overflow-flags-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/extract.py --out results/proto-bpf-loop-paired-overflow-flags-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-overflow-flags
python3 experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/inspect-loops.py --out results/proto-bpf-loop-paired-overflow-flags-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-overflow-flags
```

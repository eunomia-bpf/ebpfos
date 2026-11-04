# Signed command ordinal width under Linux overflow flags

**Question:** Does widening a signed command ordinal restore advancing-pointer
BPF while keeping `-fno-strict-overflow`? The [preceding flag comparison](../bpf-loop-paired-overflow-flags/README.md)
left a 32-bit scalar ordinal with sign extensions before both command addresses.

**Setup:** Six entries use signed `int` 32-bit (`n31/n32/n33`) or signed `long`
64-bit (`w31/w32/w33`). Only the ordinal and its inlined helper parameter change
width. All BPF and separate native entries keep the kernel overflow flag;
eight shared recurrence bodies and the C++ libbpf harness stay fixed. Entries
capture a 64-bit count masked by 255, return zero for zero/above-bound counts,
make an odd first visit, then count down two-visit groups. Command indices
0–32 and final increments at most 33 never wrap or go negative. Circular cursor
arithmetic stays unsigned 32-bit. This tests one kernel option, not full Kbuild,
a generic source rewrite or a proposed bound on Linux work.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables`, unrolling disabled.
One one-vCPU, 4-GiB KVM guest boots the canonical image in place with unchanged
stock verifier, JIT and budgets. Valid counts run four command patterns,
recurrence counts 0/112 and dominant targets 0/7; an independent single-step
oracle covers counts 0–255. Above-bound returns are not executed. Each BPF case
restores the map, attaches raw `sys_enter`, calls `getpid`, detaches, then checks
sum, final observed value and unchanged inputs/count/commands. Final snapshots
do not prove every intermediate volatile write, fault, concurrency or Linux
behavior. No cycles or re-entry cost measured.

**Result:** Guest: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC
2026 x86_64`. All six [stock loads](admission.csv) admit:

| Signed ordinal bits | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---:|---:|---:|---:|---:|---:|
| 32 | 31 | 648,293 | 16,702 | 662 | 45 |
| 64 | 31 | 623,470 | 17,461 | 759 | 43 |
| 32 | 32 | 815,268 | 20,335 | 702 | 48 |
| 64 | 32 | 701,573 | 20,124 | 730 | 48 |
| 32 | 33 | 815,268 | 20,335 | 702 | 48 |
| 64 | 33 | 701,573 | 20,124 | 730 | 48 |

Limit remains 1,000,000; `mark_read=0`. [Wide minus narrow](proof-delta.csv)
saves 24,823 processed instructions at 31 and 113,695 at 32/33. Total states
change by +759/-211 and peaks by +97/+28 respectively. Successful logs have
178-byte statistics only, without detailed states or a pruning explanation.
All [3,168 BPF](checks.csv) and [3,168 native](native-checks.csv) checks match
the [4,096-case oracle](oracle.csv); zero/one counts each have 96 checks per
backend. [Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv)
and [commands](walks.csv) retain coverage.

| Generated code | 32-bit | 64-bit |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 1,312 / 164 / 156 | 1,240 / 155 / 148 |
| Loaded slots / JIT bytes | 756 / 4,313 | 747 / 4,276 |
| Entry JIT bytes / frame bytes | 769 / 16 | 732 / 16 |
| Static BPF stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes | 641 | 657 |

[ELF](elf.csv), [functions](functions.csv), [JIT](jit-entries.csv), [stack](stack.csv)
and [native text](native-functions.csv): eight shared bodies keep zero-byte
frames. Both entries retain 29 BPF/JIT conditional branches, 24 direct call
sites and three eight-target dispatches. Native entries retain 27 branches/24 calls.

[Loop code](loop-code.csv) shows i32 versus i64 ordinal PHIs. Narrow addresses
retain two sign extensions and BPF shifts left/arithmetic-right by 32 before
each map-base addition. Wide BPF advances a map pointer one byte ahead by two,
reading group commands at offsets -1/0. Both keep 64-bit countdowns and spills
at -8/-16. Both have zero frontend signed-add `nsw` flags and zero optimized
`inbounds` GEP instructions (fixed-address constant expressions remain); the wide optimized ordinal additions are plain `add i64`.
Other range-proved arithmetic still has overflow annotations. Addressing and
layout change together; no single LLVM pass or verifier pruning cause is isolated.

Within each width only guard byte offsets 76/84 differ versus bound 32 and
relocations agree; [between widths text/relocations differ](code.csv). Read-only
comparison with preceding retained output finds narrow text/all relocations
identical to its flag-enabled entries, and wide text/all relocations identical
to its default-flags entries. All corresponding verifier counters also reproduce.
This concerns unlinked entry code, not loaded/JIT byte identity. [IR](ir.csv)
and [frontend](frontend.csv) retain unchanged dispatch structure.

**What it teaches:** A signed 64-bit ordinal recovers pointer progress with the
kernel overflow flag retained, saving BPF/JIT text and processed work without
saving spills; native text grows 16 bytes. Pointer progress is emitted despite plain ordinal additions and plain
variable-address GEP instructions; fixed-address constant expressions retain `inbounds`. This is no generic
Linux rewrite, speedup or WK gain. Next question: does an explicit command pointer
under the same flag emit a smaller loop than this wide integer ordinal?

**Data/raw:** `results/proto-bpf-loop-paired-kernel-ordinal-width-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover the one KVM run.
Compressed sources, compiler/KVM output, stock logs, public dumps and work
remain, including `kernel-overflow-flags.txt.gz`. Historical byte comparison
also cites `results/proto-bpf-loop-paired-overflow-flags-20261010/`, analyzed
in the preceding README. Byte-exact archived uncompressed work retires only
after analysis/extracts are pushed. No canonical IR/BTF/image copy, kernel/product
edit, bytecode rewrite or whole-image batch; WK's helper transports only this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-ordinal-width/run.py --out results/proto-bpf-loop-paired-kernel-ordinal-width-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-ordinal-width/extract.py --out results/proto-bpf-loop-paired-kernel-ordinal-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-kernel-ordinal-width
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-ordinal-width/inspect-loops.py --out results/proto-bpf-loop-paired-kernel-ordinal-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-kernel-ordinal-width
```
The last command also needs the retained preceding raw for its byte comparison.

The [later pointer comparison](../bpf-loop-paired-kernel-command-pointer/README.md) corrects this report's former broad annotation claim: [counts](../bpf-loop-paired-kernel-command-pointer/annotation-scope.csv) show five runtime `inbounds` constant operands per entry, despite zero such instructions. The saved IR and original instruction counts are unchanged.

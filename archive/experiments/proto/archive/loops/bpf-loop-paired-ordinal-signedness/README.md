# Signedness of a 32-bit command ordinal

**Question:** Does changing an unmasked command ordinal from unsigned 32-bit
to signed `int` preserve advancing-pointer BPF and change stock verification
work? The [preceding width prototype](../bpf-loop-paired-unmasked-width/README.md)
kept per-group address construction for the unsigned 32-bit form.

**Setup:** Six C entries at bounds 31/32/33 capture a 64-bit count masked by
255, return zero for zero or above-bound counts, make an odd first visit,
then count down two-visit groups. Only the command ordinal and its inlined
helper parameter change signedness. Valid command indices are 0–32 and final
increments at most 33: no negative index, wrap or signed overflow occurs.
Circular cursor arithmetic stays unsigned 32-bit. This fixture guard is no
proposed bound on Linux work.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g`, entries `-fno-jump-tables`, unrolling
disabled, **default overflow rules**. Eight shared recurrence bodies retain
volatile writes. A C++ harness uses the libbpf C API in one one-vCPU, 4-GiB
KVM guest booting the canonical image in place, with unchanged stock verifier,
JIT and budgets. Native variants execute separately in the same guest, untimed.
Every valid count runs four command patterns, recurrence counts 0/112 and
dominant targets 0/7. An independent single-step oracle emits counts 0–255.
Above-bound returns are not executed. Each BPF case restores the map, attaches
raw `sys_enter`, calls `getpid`, detaches, then checks sum, final observed value
and unchanged inputs/count/commands. Final snapshots do not prove every
intermediate volatile write, fault, concurrent mutation or Linux behavior.

**Result:** One completed KVM run reports `Linux (none) 7.1.8 #10 SMP PREEMPT
Tue Oct 6 18:08:32 UTC 2026 x86_64`. All six [stock loads](admission.csv) admit:

| Ordinal | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|---:|---:|
| unsigned | 31 | 655,876 | 17,294 | 678 | 45 |
| signed | 31 | 623,470 | 17,461 | 759 | 43 |
| unsigned | 32 | 757,348 | 20,105 | 696 | 47 |
| signed | 32 | 701,573 | 20,124 | 730 | 48 |
| unsigned | 33 | 757,348 | 20,105 | 696 | 47 |
| signed | 33 | 701,573 | 20,124 | 730 | 48 |

The limit remains 1,000,000, with `mark_read=0`. Signed minus unsigned
[paired deltas](proof-delta.csv) save 32,406 processed instructions at 31 and
55,775 at 32/33, while total states rise by 167/19 and peaks by 81/34.
Successful logs contain only 178-byte final statistics, without detailed states
or a pruning explanation. All [3,168 BPF](checks.csv) and [3,168 native](native-checks.csv)
checks match the [4,096-case oracle](oracle.csv); counts zero and one each
include 96 checks per backend. [Execution](execution.csv), [inputs](inputs.csv),
[permutations](permutations.csv) and [commands](walks.csv) retain the tested domain.

| Generated code | unsigned 32-bit | signed 32-bit |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 1,272 / 159 / 151 | 1,240 / 155 / 148 |
| Entry branches / direct call sites | 29 / 24 | 29 / 24 |
| Loaded program slots / JIT bytes | 751 / 4,294 | 747 / 4,276 |
| Entry JIT bytes / compiler frame bytes | 750 / 16 | 732 / 16 |
| Static BPF stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes / branches / direct call sites | 625 / 27 / 24 | 657 / 27 / 24 |

See [ELF](elf.csv), [functions](functions.csv), [JIT entries](jit-entries.csv),
[stack](stack.csv) and [native functions](native-functions.csv). Eight shared
recurrence bodies retain zero-byte frames. Each entry retains three eight-target
dispatches, with one selected call per visit. No cycles or re-entry cost measured.

[Saved loop code](loop-code.csv) shows one frontend sign extension and three
`add nsw i32` additions for signed ordinals. Optimized signed ordinal PHIs become
i64; unsigned PHIs stay i32 with zero extensions before indexed addresses.
Signed BPF advances a map pointer one byte ahead by two, reading group commands
at offsets -1/0. Unsigned BPF advances scalar `w9` and forms both command
addresses per group. Both retain a 64-bit countdown and spills at -8/-16.
Initialization, addressing and layout change together; this does not isolate
one LLVM pass or verifier mechanism. Within each form only guard byte offsets
76/84 differ versus bound 32 and relocation records agree. Between forms,
[unlinked text and relocations differ](code.csv). Signed entry text and all
relocations exactly match the preceding run's unsigned 64-bit entries; this
read-only comparison uses its saved raw, not loaded/JIT byte identity.
[IR](ir.csv) has three switches/five conditional branches and no likelihood
metadata or [frontend probability calls](frontend.csv).

**What it teaches:** Signed source arithmetic under these flags lets LLVM
promote the induction variable and emit pointer progress, saving four BPF
slots and 18 JIT bytes without saving the frame. Native text grows 32 bytes;
more reported states coexist with less processed work. The pinned
[kernel Makefile](../../../../../../kernel/Makefile) adds `-fno-strict-overflow` at line
1140. That flag was **not** used here, so this is no Linux-build benefit,
generic lowering, speedup or WK gain. Its effect on this promotion is the next
small question, still unmeasured.

**Data/raw:** `results/proto-bpf-loop-paired-ordinal-signedness-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) retain the key data.
Compressed sources, compiler output, KVM output, stock logs, public dumps and
work remain, including `kernel-overflow-flags.txt.gz`. Historical byte comparison
also cites `results/proto-bpf-loop-paired-unmasked-width-20261010/`, analyzed in
the preceding README. Byte-exact archived uncompressed work retires only after
analysis and extracts are pushed. No canonical IR/BTF/image copy, kernel/product
edit, bytecode rewriting or whole-image batch; WK's helper transports only this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/run.py --out results/proto-bpf-loop-paired-ordinal-signedness-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/extract.py --out results/proto-bpf-loop-paired-ordinal-signedness-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness
python3 experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/inspect-loops.py --out results/proto-bpf-loop-paired-ordinal-signedness-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness
```
The last command also needs the retained preceding raw for its byte comparison.

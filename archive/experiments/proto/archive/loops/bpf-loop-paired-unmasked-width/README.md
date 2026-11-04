# Width of an unmasked command ordinal

**Question:** Does narrowing an unmasked command ordinal from unsigned long
64-bit to unsigned 32-bit preserve advancing-pointer BPF and its stock
verification cost? The [preceding prototype](../bpf-loop-paired-unmasked-ordinal/README.md)
found that the wide ordinal became a pointer one command byte ahead of the
current visit, with direct loads at offsets -1/0.

**Setup:** Six C entries at bounds 31/32/33 capture `unsigned long records =
data.records & 255`, return zero for zero or above-bound counts, make an odd
first visit when needed, then count down `records >> 1` two-visit groups.
Both index `data.commands[ordinal]` without masking the command index.
Only the ordinal and its inlined visit-helper parameter change from unsigned
long to unsigned. Valid counts read positions 0–32; neither width wraps or
overflows. Circular cursor arithmetic stays 32-bit; count and group countdown
stay 64-bit. Source visit order, volatile command reads and recurrence writes
agree. This fixture guard is no proposed bound on Linux work.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`, unrolling
disabled. Eight shared recurrence bodies compile once and keep volatile
writes. A C++ harness uses the libbpf C API. One one-vCPU, 4-GiB KVM guest
boots the canonical image in place, with unchanged stock verifier, JIT and
budgets. Each entry loads once. Native variants execute separately in the
same guest, untimed. Every valid count runs forward/backward/alternating/random
commands, recurrence counts 0/112 and dominant targets 0/7. Actual inputs,
permutations and command bytes are saved. An independent single-step recurrence
oracle uses a signed circular position and emits counts 0–255. Above-bound
returns are not executed.

Each BPF case restores the map, attaches raw `sys_enter`, calls `getpid`,
detaches and compares sum, final observed value and unchanged inputs, count
and commands. Extraction checks exact case coverage, empty sentinels and
oracle periodicity. Final snapshots do not prove every intermediate volatile
write, fault, concurrent mutation or Linux behavior. No cycles or re-entry cost.

**Result:** One completed KVM run on `Linux (none) 7.1.8 #10 SMP PREEMPT Tue
Oct 6 18:08:32 UTC 2026 x86_64`. All six [stock loads](admission.csv) admit:

| Ordinal bits | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---:|---:|---:|---:|---:|---:|
| 64 | 31 | 623,470 | 17,461 | 759 | 43 |
| 32 | 31 | 655,876 | 17,294 | 678 | 45 |
| 64 | 32 | 701,573 | 20,124 | 730 | 48 |
| 32 | 32 | 757,348 | 20,105 | 696 | 47 |
| 64 | 33 | 701,573 | 20,124 | 730 | 48 |
| 32 | 33 | 757,348 | 20,105 | 696 | 47 |

The limit remains 1,000,000 processed instructions, with `mark_read=0`.
[Paired deltas](proof-delta.csv) show narrowing adds 32,406 processed
instructions at 31 and 55,775 at 32/33. Total states fall by 167/19 and peak
states by 81/34 respectively. Maximum states per instruction rise by two at
31 and fall by one at 32/33. Bounds 32/33 have identical statistics within
each width. Wide controls reproduce the preceding run. Successful logs have
only 178-byte final statistics, without detailed states or a pruning explanation.

All [3,168 BPF checks](checks.csv) and [3,168 native checks](native-checks.csv)
match the [4,096-case independent oracle](oracle.csv). Counts zero and one
each include 96 BPF and 96 native checks. See [execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv) and [commands](walks.csv).

| Generated code | 64-bit ordinal | 32-bit ordinal |
|---|---:|---:|
| Entry ELF bytes | 1,240 | 1,272 |
| Entry BPF slots / instructions | 155 / 148 | 159 / 151 |
| Entry conditional branches / direct call sites | 29 / 24 | 29 / 24 |
| Loaded program slots including shared bodies | 747 | 751 |
| Loaded program JIT bytes | 4,276 | 4,294 |
| Entry JIT bytes | 732 | 750 |
| Compiler-reported entry frame bytes | 16 | 16 |
| Static BPF stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes / branches / direct call sites | 657 / 27 / 24 | 625 / 27 / 24 |

See [ELF](elf.csv), [functions](functions.csv), [JIT entries](jit-entries.csv),
[stack](stack.csv) and [native functions](native-functions.csv). Eight recurrence
bodies remain shared with zero-byte BPF frames. Both entries retain three
eight-target dispatches ordered 1,5,3,7,0,4,2,6, and one selected call per
executed visit. Static call sites do not count those executions. Native text
shrinks by 32 bytes while BPF/JIT text grows; no speed was measured.

[Saved loop code](loop-code.csv) shows i64 versus i32 ordinal PHIs in optimized
IR. Narrow IR keeps zero extensions before both indexed command addresses.
Wide BPF advances the map pointer in `r9` by two at slot 64 and loads group
commands at offsets -1/0 at slots 109/147. Narrow BPF advances scalar `w9`
by two at slot 60, adds the map base to that value at slots 105/107, then
loads the first group command at slot 108. For the second, it copies `w9`,
adds one with 32-bit arithmetic, adds the map base and loads at slot 151.
Thus removing the mask does not by itself produce pointer progress for the
narrow ordinal. Both keep 64-bit group countdowns in `r8` and spills at -8/-16.
Initialization, address arithmetic, instruction order and layout change together;
the measurements do not isolate one verifier mechanism or LLVM pass decision.

Within each width, versus bound 32 only guard bytes 76/84 differ and relocation
layout agrees. Between widths, [unlinked text and relocation positions differ](code.csv):
narrow entries have 32 relocation records versus 31 for wide. These are
read-only comparisons of ordinary compiler output, not bytecode rewriting or
claims of loaded/JIT byte identity. [IR](ir.csv) has three switches/five
conditional branches per entry, with no likelihood metadata or
[frontend probability calls](frontend.csv).

**What it teaches:** Narrowing this unmasked index retains per-group address
construction instead of advancing-pointer BPF. It increases text and processed
verification work, without changing the frame, while reducing native text and
reported total/peak states. Unsigned wrap semantics differ in general even
though this bounded source domain never wraps; source equivalence here does
not require the compiler to choose identical induction variables. This is no
speedup, generic Linux lowering or WK gain. A next small question is whether
a signed 32-bit ordinal preserves pointer progress at these same safe counts.

**Data/raw:** `results/proto-bpf-loop-paired-unmasked-width-20261010/`.
This analysis cites the one run; adjacent CSVs retain its key data, together
below 1 MB. Sources, compiler output, KVM output, full stock logs, public
dumps and generated work are compressed. Compressed raw remains; byte-exact
archived uncompressed work retires only after analysis and extracts are
pushed. No canonical IR/BTF/image copy, kernel/product edit, bytecode rewriting
or whole-image batch. WK's guest helper transports this fixture only.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/run.py --out results/proto-bpf-loop-paired-unmasked-width-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/extract.py --out results/proto-bpf-loop-paired-unmasked-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-unmasked-width
python3 experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/inspect-loops.py --out results/proto-bpf-loop-paired-unmasked-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-unmasked-width
```

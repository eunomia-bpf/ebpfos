# Four-visit remainder before or after the loop

**Question:** Does moving the four-visit remainder after the full groups reduce
stock verification work and admit bound 36? The
[preceding remainder-first form](../bpf-loop-four-visit-groups/README.md)
rejected at bounds 34/35/36.

**Setup:** Six entries retain captured 64-bit counts masked by 255, explicit
volatile byte command pointers, zero/above-bound returns, four visits per group
and the same eight recurrence bodies. `q34/q35/q36` execute up to three remainder
visits first; `l34/l35/l36` execute them last. Only `REMAINDER_LAST` differs
between same-bound builds. Both execute visits 0 through `records-1` in order,
including each recurrence call, sum update, volatile command read, index update
and command advance. They capture the same count once and compute remainder
modulo four/group count divided by four. This is a bounded fixture, not a
kernel function, a generic Linux lowering or a proposed work limit.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
unrolling disabled; separate native entries keep the same overflow flag.
C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in
place with unchanged stock verifier/JIT/budgets. Guest: `Linux (none) 7.1.8 #10
SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026 x86_64`. No whole-image batch;
WK's helper transports only this fixture.

**Result:** [Stock verdicts and states](admission.csv):

| Remainder | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---|---:|---:|---:|---:|
| first | 34 | work limit | 1,000,001 | 29,177 | 1,225 | 61 |
| first | 35 | work limit | 1,000,001 | 29,177 | 1,225 | 61 |
| first | 36 | work limit | 1,000,001 | 29,088 | 1,208 | 53 |
| last | 34 | admit | 790,365 | 28,649 | 1,473 | 42 |
| last | 35 | admit | 790,365 | 28,649 | 1,473 | 42 |
| last | 36 | admit | 918,727 | 34,150 | 1,481 | 50 |

First-form failures report `BPF program is too large. Processed 1000001 insn`,
`rc=-7`, errno 7, against limit 1,000,000; `mark_read=0` throughout.
[Last minus first](proof-delta.csv) gives processed differences -209,636/-209,636/
-81,274. First counters stop at the budget; these are differences against the
failed prefixes, not exact savings against hypothetical completed verification.
Peak states increase 248/248/273 despite admission, and total states at 36
increase 5,062. Fewer peak or total states are not necessary for this work reduction.

All [1,728 admitted BPF checks](checks.csv) and [3,456 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). Counts run
0 through each bound, four command patterns, recurrence counts 0/112 and target
distributions dominated by 0/7. Each admitted entry covers all four remainder
classes; bound-36 BPF executes. Zero/one counts each have 48 BPF and 96 native
checks. Rejected first-form BPF entries never execute; above-bound returns are
not executed. Checks compare final sum/observed value and unchanged inputs/count/
commands. Final snapshots do not prove every intermediate volatile write, faults,
concurrency or Linux behavior. [Execution](execution.csv), [inputs](inputs.csv),
[permutations](permutations.csv), [commands](walks.csv). No cycles or bounded-step
re-entry cost measured.

| Generated code, all bounds | remainder first | remainder last |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 2,704 / 338 / 325 | 2,640 / 330 / 319 |
| BPF conditional branches / direct call sites | 63 / 56 | 62 / 56 |
| Compiler frame bytes / static stack loads / stores | 32 / 7 / 5 | 40 / 15 / 7 |
| Native entry bytes / conditional branches / direct calls | 1,407 / 59 / 56 | 1,323 / 56 / 56 |

[ELF](elf.csv), [stack](stack.csv), [native text](native-functions.csv),
[IR](ir.csv)/[frontend](frontend.csv): both retain seven dispatch switches and
seven IR conditional branches, with no probability hints. Fixed-address/debug
inbounds constant operands remain despite zero plain inbounds GEP instructions.
Shared bodies have zero-byte frames. Admitted last entries load 922 slots and
JIT 5,036 total/1,492 entry bytes, with 62 branches and 56 direct calls;
[functions](functions.csv), [entry JIT](jit-entries.csv). No first-form loaded/JIT
sizes are claimed because those entries reject.

[Saved code and traces](loop-code.csv): first text, relocations and counters
exactly reproduce the preceding same-bound controls. Within each form only
guard bytes 76/84 differ versus bound 35, and relocations agree. Between forms
[ordinary compiler output differs](code.csv); no bytecode rewriting. The first
form's failed logs retain count/quotient/continuation ranges. Successful last
logs contain only 179-byte statistics, so no last-form verifier states are claimed.
Emitted last code tests `r7 >= 4` at slot 18, shifts that count at 25, advances
the cursor by four at 35 and decrements/tests the count at 38/40. These compiler
operations describe the shape, not an inferred successful-state trace. Full
first logs are 72,349/72,349/88,691 bytes and remain compressed.

**What it teaches:** Remainder placement changes stock admission at identical
visit bounds without changing source visit/effect order. Last placement admits
36 here despite more stack accesses, a larger frame and higher peak states.
The measurements do not isolate a particular pruning cause or establish a
generic Linux rewrite/performance gain. No WK admission credit. Next question:
which of bounds 37/38/39 the remainder-last form admits before its next work limit.

**Data/raw:** `results/proto-bpf-loop-four-remainder-placement-20261010/`; this
analysis and adjacent CSVs (together below 1 MB) cover one KVM run. Historical
comparison cites `results/proto-bpf-loop-four-visit-groups-20261010/`, analyzed
by its report. Compressed sources, compiler/KVM output, complete stock logs,
public dumps and archived work remain. Byte-exact archived scratch retires only
after analysis and extracts are pushed. No canonical IR/BTF/image copy or
kernel/product edit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-four-remainder-placement/run.py --out results/proto-bpf-loop-four-remainder-placement-NEW
python3 experiments/proto/archive/loops/bpf-loop-four-remainder-placement/extract.py --out results/proto-bpf-loop-four-remainder-placement-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-remainder-placement
python3 experiments/proto/archive/loops/bpf-loop-four-remainder-placement/inspect-loops.py --out results/proto-bpf-loop-four-remainder-placement-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-remainder-placement
```
The last command also needs the retained preceding raw.

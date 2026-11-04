# Three visits per loop iteration

**Question:** Can three-visit grouping admit the bound-36 command walk that
[paired grouping rejected](../bpf-loop-paired-kernel-next-bounds/README.md), with
unchanged stock verifier budgets?

**Setup:** Six entries use explicit volatile byte command pointers and captured
64-bit counts masked by 255. `p34/p35/p36` retain the preceding odd-first paired
countdown; `t34/t35/t36` execute `records % 3` visits first, then `records / 3`
groups of three. The one/two-visit remainder uses branches, not another loop.
Every visit retains its recurrence call, sum update, volatile command read,
index update and command advance in order. All entries retain zero/above-bound
returns and `-fno-strict-overflow` in both BPF and separate native builds.
This is a bounded fixture, not a kernel function or proposed Linux work limit.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables`, loop unrolling disabled;
C++ libbpf harness, unchanged eight recurrence bodies. One one-vCPU, 4-GiB
KVM guest boots the canonical image in place with stock verifier, JIT and
budgets unchanged. Guest: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6
18:08:32 UTC 2026 x86_64`. No whole-image batch; WK's helper transports only
this fixture.

**Result:** [Stock verdicts and states](admission.csv):

| Group width | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---|---:|---:|---:|---:|
| 2 | 34 | admit | 948,671 | 27,567 | 774 | 51 |
| 2 | 35 | admit | 948,671 | 27,567 | 774 | 51 |
| 2 | 36 | work limit | 1,000,001 | 29,205 | 738 | 48 |
| 3 | 34 | map bounds | 7,502 | 120 | 120 | 4 |
| 3 | 35 | map bounds | 7,502 | 120 | 120 | 4 |
| 3 | 36 | map bounds | 7,502 | 120 | 120 | 4 |

Paired bound 36 reports `BPF program is too large. Processed 1000001 insn`,
`rc=-7`, errno 7. All three-visit loads report `rc=-13`, errno 13:
`invalid access to map value, value_size=6424 off=6424 size=1`, followed by
`R1 min value is outside of the allowed memory range`. All limits are 1,000,000;
`mark_read=0`. [Numerical deltas](proof-delta.csv) compare different stopping
causes; the smaller triple work count is not an admission or efficiency gain.

[Compiler output and saved trace extracts](loop-code.csv) show the gap directly.
The three-visit optimized IR computes an `udiv i8` by three, then multiply and
subtract for the remainder. Emitted BPF uses `w8 /= 3` at slot 13. The bound
check at slot 9 refines a separate 64-bit masked/biased count; a fresh `w3 &= 255`
at slot 11 retains range 0–255. The quotient's first logged range is 0–85.
The first loop test at slot 114 checks `w3 >= 3`, while the countdown uses `r8`;
the first decrement retains -1–84. The trace later contains `R8=-92` and a
pointer at map byte 6,422 before its `+2` read rejects. This supports lost count
relations in the observed abstract path; it does not establish every verifier
path or a generic fix. Valid source counts at most 36 need at most twelve
three-visit groups and command reads only through index 35.

All [1,136 admitted BPF checks](checks.csv) and [3,456 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). Counts run
0 through each bound, four command patterns, recurrence counts 0/112 and target
distributions dominated by 0/7. Triple native checks cover all remainder classes;
none of the rejected triple BPF entries executes. BPF zero/one counts each have
32 checks; native each has 96. Above-bound returns are not executed. Checks
compare final sum/observed value and unchanged inputs/count/commands; snapshots
do not prove every intermediate volatile write, faults, concurrency or Linux behavior.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv). No timing or re-entry cost measured.

| Generated code, all bounds | paired | three visits |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 1,224 / 153 / 146 | 2,056 / 257 / 246 |
| BPF conditional branches / direct call sites | 29 / 24 | 46 / 40 |
| Compiler frame bytes / static stack loads / stores | 16 / 2 / 2 | 32 / 8 / 5 |
| Native entry bytes / conditional branches / direct calls | 657 / 27 / 24 | 1,083 / 43 / 40 |

[ELF](elf.csv), [stack](stack.csv), [native text](native-functions.csv),
[IR](ir.csv)/[frontend](frontend.csv): three/five dispatch switches, no probability
hints; fixed-address/debug inbounds constant operands remain, despite zero plain
inbounds GEP instructions. Admitted paired entries load 745 slots, JIT 4,271
bytes total/727 entry bytes; [functions](functions.csv), [entry JIT](jit-entries.csv).
No loaded/JIT sizes are claimed for rejected entries.

Paired text, relocations and counters exactly reproduce the preceding same-bound
controls. Within each form only guard bytes differ versus bound 35: paired offsets
76/84; triple 68/76, with equal relocations. [Between-form comparison](code.csv)
records unequal ordinary compiler output, never bytecode rewriting. Successful
logs retain 178-byte statistics; paired failure 81,216 bytes, triple failures
727,553 bytes each, all saved compressed.

**What it teaches:** Fewer source loop iterations can encounter a different stock
failure before complexity can be compared. Here three-visit grouping loses useful
count relations, increases text/stack, and does not admit bound 36. The remainder
and quotient lowering matter alongside the loop body. No WK admission gain or
Linux lowering claim. Next question: does four-visit grouping, with power-of-two
remainder/quotient operations, retain the count proof and admit the same bound?

**Data/raw:** `results/proto-bpf-loop-three-visit-groups-20261010/`; this analysis
and adjacent CSVs (together below 1 MB) cover the one KVM run. Historical comparison
cites `results/proto-bpf-loop-paired-kernel-next-bounds-20261010/`, analyzed by the
preceding report. Compressed sources, compiler/KVM output, stock logs, public dumps
and archived work remain. Byte-exact archived scratch retires only after analysis
and extracts are pushed. No canonical IR/BTF/image copy or kernel/product edits.

```sh
python3 experiments/proto/archive/loops/bpf-loop-three-visit-groups/run.py --out results/proto-bpf-loop-three-visit-groups-NEW
python3 experiments/proto/archive/loops/bpf-loop-three-visit-groups/extract.py --out results/proto-bpf-loop-three-visit-groups-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-three-visit-groups
python3 experiments/proto/archive/loops/bpf-loop-three-visit-groups/inspect-loops.py --out results/proto-bpf-loop-three-visit-groups-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-three-visit-groups
```
The last command also needs the retained preceding raw.

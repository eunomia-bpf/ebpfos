# Four-visit loops when a tenth full group becomes possible

**Question:** Does remainder-last four-visit grouping admit bounds 40/41/42,
where a tenth full group becomes possible? The [preceding prototype](../bpf-loop-four-next-bounds/README.md)
admitted bounds 37/38/39 with identical work counters. Bound 39 is repeated as
an admission control; this run has four entries and no first-placement entries.

**Setup:** Only the guard bounds change: `l39/l40/l41/l42`. The fixture body is
byte-identical source to the preceding one. Captured 64-bit count masked by 255,
explicit volatile byte command pointer, four visits per countdown group, up to
three remainder visits afterward, zero/above-bound returns and shared eight
recurrence bodies remain. Visits 0 through `records-1` and their effects retain
source order. Valid command reads end at index 41, with final progress at most
42. This is a bounded fixture, not a kernel function or a generic Linux limit.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
unrolling disabled; separate native entries use the same overflow flag.
C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in
place with stock verifier/JIT/budgets unchanged. Guest: `Linux (none) 7.1.8 #10
SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026 x86_64`. No whole-image batch;
WK's helper transports only this fixture.

**Result:** [Stock verdicts and states](admission.csv):

| Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 39 | admit | 918,727 | 34,150 | 1,481 | 50 |
| 40 | work limit | 1,000,001 | 36,846 | 1,425 | 52 |
| 41 | work limit | 1,000,001 | 36,846 | 1,425 | 52 |
| 42 | work limit | 1,000,001 | 36,846 | 1,425 | 52 |

Failures report `BPF program is too large. Processed 1000001 insn`, `rc=-7`,
errno 7, against limit 1,000,000; `mark_read=0` throughout. The successful
load's saved errno 22 is incidental; its load return is zero.
[The 37–42 series](bound-series.csv) contains seven rows, including both runs
of bound 39. The control reproduces the preceding counters. Combined with the
preceding measured admission range, 40 is the first observed last-placement
rejection. This boundary applies to this fixture/compiler/stock-verifier pair.
[Failure minus control](proof-delta.csv): processed +81,274, total states +2,696,
peak -56 and maximum per instruction +2. Failures stop at the budget, so these
compare stopped prefixes with a completed verification, not exact full-proof costs.

All [640 admitted BPF checks](checks.csv) and [2,656 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). BPF executes
only bound 39, counts 0 through 39; native executes each entry's valid counts
0 through its bound. Four command patterns, recurrence counts 0/112 and target
distributions dominated by 0/7 are covered. Zero/one counts each have 16 BPF
and 64 native checks; BPF count 39 has 16 checks. Native counts 40/41/42 have
48/32/16 checks. All four remainder classes execute. Rejected BPF entries never
execute; above-bound returns are not executed. Checks compare final sum/observed
value and unchanged inputs/count/commands. Final snapshots do not prove every
intermediate volatile write, faults, concurrency or Linux behavior.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv). No timing or bounded-step re-entry cost measured.

| Generated entry code, all four bounds | Measurement |
|---|---:|
| ELF bytes / BPF slots / instructions | 2,640 / 330 / 319 |
| BPF conditional branches / direct call sites | 62 / 56 |
| Compiler frame bytes / static stack loads / stores | 40 / 15 / 7 |
| Native bytes / conditional branches / direct calls | 1,323 / 56 / 56 |

[ELF](elf.csv), [stack](stack.csv), [native text](native-functions.csv),
[IR](ir.csv)/[frontend](frontend.csv): seven dispatch switches and seven IR
conditional branches, no probability hints. Zero plain inbounds GEP instructions
coexist with four runtime and one debug inbounds constant operands. Frontend
32/64-bit additions have no `nsw` flags. Shared bodies retain zero-byte frames.
The admitted entry loads 922 slots and JIT 5,036 total/1,492 entry bytes;
[functions](functions.csv), [entry JIT](jit-entries.csv). Rejected entries have
no loaded/JIT sizes.

[Saved code and traces](loop-code.csv): bound 39's text and relocations reproduce
the preceding bound 39 exactly. For bounds 40/41/42 versus that control, only
guard bytes 76/84 differ and relocations agree. [Current comparisons](code.csv)
record ordinary compiler output; no bytecode rewriting. Detailed failed logs
retain count 1–40/41/42 after guard slot 10, remainder 0–3 at slot 16, count
4–40/41/42 at loop entry 18, quotient 1–10 after shift 25, decrement 0–9 at
38 and continuation 1–9 at 40. These are selected logged states, not every path
or a proof of a particular pruning mechanism. The failure tail is at fourth
command handling, followed by the work-limit message. Finite loop facts and a
40-byte frame do not prevent work exhaustion. Each failed log is 88,700 bytes;
the successful control retains only 179-byte statistics, with no detailed states.

**What it teaches:** A tenth possible full group exhausts verification work in
this source form even though generated code and stack sizes stay fixed. A lower
peak state count than an admitted control does not predict admission. No generic
Linux rewrite, CPU performance or WK admission gain follows. Next question:
would outlining record dispatch into a separately verified scalar-argument
function admit bound 40, and what calls, code and stack would that cost?

**Data/raw:** `results/proto-bpf-loop-four-tenth-group-20261010/`; this analysis
and adjacent CSVs (together below 1 MB) cover one KVM run. Historical comparisons
and the series cite `results/proto-bpf-loop-four-next-bounds-20261010/`, analyzed
by its report. Compressed sources, compiler/KVM output, complete stock logs,
public dumps and archived work remain. Byte-exact archived scratch retires only
after analysis and extracts are pushed. No canonical IR/BTF/image copy or
kernel/product edit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-four-tenth-group/run.py --out results/proto-bpf-loop-four-tenth-group-NEW
python3 experiments/proto/archive/loops/bpf-loop-four-tenth-group/extract.py --out results/proto-bpf-loop-four-tenth-group-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-tenth-group
python3 experiments/proto/archive/loops/bpf-loop-four-tenth-group/inspect-loops.py --out results/proto-bpf-loop-four-tenth-group-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-tenth-group
```
The last command also needs the retained preceding raw.

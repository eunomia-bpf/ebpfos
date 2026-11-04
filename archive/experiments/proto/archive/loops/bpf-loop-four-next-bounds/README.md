# Four-visit loops at the next three bounds

**Question:** Does the remainder-last four-visit walk admit bounds 37/38/39
before reaching its next stock work limit? The
[preceding prototype](../bpf-loop-four-remainder-placement/README.md) admitted
last placement through 36 and rejected first placement at 34/35/36.

**Setup:** Six entries change only the guard bounds: `q37/q38/q39` retain first
remainder placement, `l37/l38/l39` retain last placement. The fixture body is
byte-identical source to the preceding one. Captured 64-bit count masked by 255,
explicit volatile byte command pointer, up to three remainder visits, four visits
per countdown group, zero/above-bound returns and shared eight recurrence bodies
remain. Both forms execute visits 0 through `records-1` and their effects in order.
This is a bounded fixture, not a kernel function, a generic lowering or a Linux
work limit. Valid command reads end at index 38 and final progress at most 39.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
unrolling disabled; separate native entries keep the same overflow flag.
C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in
place with stock verifier/JIT/budgets unchanged. Guest: `Linux (none) 7.1.8 #10
SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026 x86_64`. No whole-image batch;
WK's helper transports only this fixture.

**Result:** [Stock verdicts and states](admission.csv):

| Remainder | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---|---:|---:|---:|---:|
| first | 37 | work limit | 1,000,001 | 29,088 | 1,208 | 53 |
| first | 38 | work limit | 1,000,001 | 29,088 | 1,208 | 53 |
| first | 39 | work limit | 1,000,001 | 29,088 | 1,208 | 53 |
| last | 37 | admit | 918,727 | 34,150 | 1,481 | 50 |
| last | 38 | admit | 918,727 | 34,150 | 1,481 | 50 |
| last | 39 | admit | 918,727 | 34,150 | 1,481 | 50 |

First failures report `BPF program is too large. Processed 1000001 insn`,
`rc=-7`, errno 7, against limit 1,000,000; `mark_read=0` throughout.
[The 36–39 series](bound-series.csv), including preceding raw, has identical
counters within each form. All those bounds permit at most nine full groups,
while the remainder at each maximum count varies from zero through three. Equality of
these measured counters does not establish which verifier abstraction causes it.
Last placement's next work-limit boundary is still unknown.
[Last minus first](proof-delta.csv): processed -81,274, total states +5,062,
peak +273, maximum per instruction -3 at each current bound. Failed work stops
at the budget; these are prefix comparisons, not exact completed-proof savings.

All [1,872 admitted BPF checks](checks.csv) and [3,744 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). Each entry
covers valid counts 0 through its bound, four command patterns, recurrence counts
0/112 and target distributions dominated by 0/7. Each admitted entry covers all
four remainder classes; BPF executes counts 37/38/39 in 48/32/16 checks.
Zero/one counts each have 48 BPF and 96 native checks. Rejected first-form BPF
never executes; above-bound returns are not executed. Checks compare final sum/
observed value and unchanged inputs/count/commands. Final snapshots do not prove
every intermediate volatile write, faults, concurrency or Linux behavior.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv). No timing or bounded-step re-entry cost measured.

| Generated code, all current bounds | remainder first | remainder last |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 2,704 / 338 / 325 | 2,640 / 330 / 319 |
| BPF conditional branches / direct call sites | 63 / 56 | 62 / 56 |
| Compiler frame bytes / static stack loads / stores | 32 / 7 / 5 | 40 / 15 / 7 |
| Native entry bytes / conditional branches / direct calls | 1,407 / 59 / 56 | 1,323 / 56 / 56 |

[ELF](elf.csv), [stack](stack.csv), [native text](native-functions.csv),
[IR](ir.csv)/[frontend](frontend.csv): seven dispatch switches and seven IR
conditional branches in both forms, no probability hints. Fixed-address/debug
inbounds constant operands remain despite zero plain inbounds GEP instructions.
Shared bodies retain zero-byte frames. Admitted last entries load 922 slots and
JIT 5,036 total/1,492 entry bytes, with 62 branches and 56 direct calls;
[functions](functions.csv), [entry JIT](jit-entries.csv). No first-form loaded/JIT sizes.

[Saved code and traces](loop-code.csv): within each form versus current bound 38
or preceding bound 36, only guard bytes 76/84 differ and relocations agree.
[Between-form comparison](code.csv) records ordinary compiler output, never
bytecode rewriting. Detailed first-form logs retain count 1–37/38/39 at slot 10,
then 4–37/38/39 at loop entry, quotient 1–9, decrement 0–8 and continuation 1–8.
These are selected logged states, not every path. Successful last logs contain
only 179-byte statistics; no last verifier states are claimed. Its emitted code
still checks/shifts the count at 18/25 and decrements/tests at 38/40. All full
first logs are 88,691 bytes, retained compressed.

**What it teaches:** Last placement's measured admission extends through 39;
the 36–39 counters stay equal despite additional executed remainder cases.
Static code/frame sizes also stay fixed, apart from guard immediates. Source
iteration/group arithmetic helps choose the next test but does not locate the
unknown failure boundary or establish one pruning cause. No generic Linux rewrite,
CPU performance or WK admission gain. Next question: which bounds 40/41/42 admit
when a tenth full group becomes possible?

**Data/raw:** `results/proto-bpf-loop-four-next-bounds-20261010/`; this analysis
and adjacent CSVs (together below 1 MB) cover one KVM run. Historical comparisons
and the series cite `results/proto-bpf-loop-four-remainder-placement-20261010/`,
analyzed by its report. Compressed sources, compiler/KVM output, complete stock
logs, public dumps and archived work remain. Byte-exact archived scratch retires
only after analysis and extracts are pushed. No canonical IR/BTF/image copy or
kernel/product edit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-four-next-bounds/run.py --out results/proto-bpf-loop-four-next-bounds-NEW
python3 experiments/proto/archive/loops/bpf-loop-four-next-bounds/extract.py --out results/proto-bpf-loop-four-next-bounds-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-next-bounds
python3 experiments/proto/archive/loops/bpf-loop-four-next-bounds/inspect-loops.py --out results/proto-bpf-loop-four-next-bounds-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-next-bounds
```
The last command also needs the retained preceding raw.

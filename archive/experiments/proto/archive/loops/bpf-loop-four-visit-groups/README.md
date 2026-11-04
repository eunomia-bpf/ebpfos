# Four visits per loop iteration

**Question:** Does four-visit grouping retain the count bounds lost by the
[three-visit form](../bpf-loop-three-visit-groups/README.md), and admit the same
bound-36 command walk within unchanged stock verifier limits?

**Setup:** Six entries retain explicit volatile byte command pointers, captured
64-bit counts masked by 255, zero/above-bound returns and the same eight recurrence
bodies. `p34/p35/p36` are preceding paired controls. `q34/q35/q36` execute
`records % 4` visits first (up to three nested branches), then `records / 4`
countdown groups of four. Each visit retains its recurrence call, sum update,
volatile command read, index update and command advance in order. Both BPF and
separate native builds keep `-fno-strict-overflow`. This is a bounded fixture,
not a kernel function, a generic lowering or a proposed bound on Linux work.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables`, unrolling disabled;
C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in
place with stock verifier/JIT/budgets unchanged. Guest: `Linux (none) 7.1.8 #10
SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026 x86_64`. No whole-image batch; WK's
helper transports only this fixture.

**Result:** [Stock admission and state counts](admission.csv):

| Group width | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---|---:|---:|---:|---:|
| 2 | 34 | admit | 948,671 | 27,567 | 774 | 51 |
| 2 | 35 | admit | 948,671 | 27,567 | 774 | 51 |
| 2 | 36 | work limit | 1,000,001 | 29,205 | 738 | 48 |
| 4 | 34 | work limit | 1,000,001 | 29,177 | 1,225 | 61 |
| 4 | 35 | work limit | 1,000,001 | 29,177 | 1,225 | 61 |
| 4 | 36 | work limit | 1,000,001 | 29,088 | 1,208 | 53 |

All four failures report `BPF program is too large. Processed 1000001 insn`,
`rc=-7`, errno 7, against limit 1,000,000; `mark_read=0`. The four-visit form
rejects even at 34/35, where paired controls admit. [Four minus paired counters](proof-delta.csv)
record 51,330 more processed instructions at 34/35 and zero difference at 36;
rejected counters stop at the budget, so these are not complete proof-cost comparisons.

[Saved compiler code and trace states](loop-code.csv) show the desired bounds
in the four-visit form's first logged path. Slot 10 retains captured count
1–34/35/36. Slot 15 masks the remainder to 0–3; slot 157 constrains the same
64-bit count to 4–34/35/36 before slot 158 shifts it right by two. The resulting
group range is 1–8/8/9, then 0–7/7/8 after the first decrement and 1–7/7/8
on continuation. No quotient division instruction or negative countdown appears
in these saved states. This differs from the triple's 0–85 quotient and negative
countdown. It does not prove all later paths or memory accesses beyond rejection.
The measured first failure here is verification work, not that earlier map-bound error.

All [1,136 admitted BPF checks](checks.csv) and [3,456 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). Each native
entry covers counts 0 through its bound, including all four remainder classes,
four command patterns, recurrence counts 0/112 and target distributions dominated
by 0/7. None of the rejected four-visit BPF entries executes; no BPF length-36
case executes. BPF zero/one counts each have 32 checks; native each has 96.
Above-bound returns are not executed. Checks compare final sum/observed value and
unchanged inputs/count/commands; snapshots do not prove every intermediate volatile
write, faults, concurrency or Linux behavior. [Execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv), [commands](walks.csv).
No cycles or bounded-step re-entry costs measured.

| Generated code, all bounds | paired | four visits |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 1,224 / 153 / 146 | 2,704 / 338 / 325 |
| BPF conditional branches / direct call sites | 29 / 24 | 63 / 56 |
| Compiler frame bytes / static stack loads / stores | 16 / 2 / 2 | 32 / 7 / 5 |
| Native entry bytes / conditional branches / direct calls | 657 / 27 / 24 | 1,407 / 59 / 56 |

[ELF](elf.csv), [stack](stack.csv), [native text](native-functions.csv),
[IR](ir.csv)/[frontend](frontend.csv): three/seven dispatch switches, no probability
hints. Fixed-address/debug inbounds constant operands remain despite zero plain
inbounds GEP instructions. Shared bodies retain zero-byte frames. Admitted paired
entries load 745 slots and JIT 4,271 total/727 entry bytes; [functions](functions.csv),
[entry JIT](jit-entries.csv). No loaded/JIT sizes are claimed for rejected entries.

Paired text, relocations and counters exactly reproduce the preceding same-bound
controls. Within each form only guard bytes 76/84 differ versus bound 35, with
equal relocations. [Between-form comparison](code.csv) records ordinary compiler
output, never bytecode rewriting. Successful logs contain 178-byte statistics;
paired failure 81,216 bytes, four-visit failures 72,349/72,349/88,691 bytes.
All full logs remain compressed.

**What it teaches:** Power-of-two grouping retains useful count ranges in this
trace but still fails admission earlier in the tested bound sequence than paired
grouping. Larger loop/remainder code can outweigh fewer iterations. Counts alone
do not isolate one pruning cause or establish a generic Linux rewrite. No WK
admission gain. Next question: does moving the four-visit remainder after the
full groups reduce verification work while preserving the same visits and effects?

**Data/raw:** `results/proto-bpf-loop-four-visit-groups-20261010/`; this analysis
and adjacent CSVs (together below 1 MB) cover one KVM run. Historical byte comparison
cites `results/proto-bpf-loop-paired-kernel-next-bounds-20261010/`, analyzed by
its report; the linked triple report covers its own raw. Compressed sources,
compiler/KVM output, complete stock logs, public dumps and archived work remain.
Byte-exact archived scratch retires only after analysis and extracts are pushed.
No canonical IR/BTF/image copy or kernel/product edit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-four-visit-groups/run.py --out results/proto-bpf-loop-four-visit-groups-NEW
python3 experiments/proto/archive/loops/bpf-loop-four-visit-groups/extract.py --out results/proto-bpf-loop-four-visit-groups-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-visit-groups
python3 experiments/proto/archive/loops/bpf-loop-four-visit-groups/inspect-loops.py --out results/proto-bpf-loop-four-visit-groups-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-visit-groups
```
The last command also needs the retained paired-control raw.

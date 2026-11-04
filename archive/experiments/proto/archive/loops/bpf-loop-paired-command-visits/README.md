# Two command visits per countdown iteration

**Question:** Does grouping two visits per countdown iteration change the
bound-33 stock rejection while preserving ordered command reads and
recurrence writes? The [preceding prototype](../bpf-loop-derived-command-index/README.md)
kept the same pointer progress and exhausted verification work at that bound.

**Setup:** Six C entries capture `unsigned long records = data.records & 255`
once and return result zero for zero or above-bound counts. Bounds are
31/32/33. Controls count down one visit per iteration. Pairs count down
`records >> 1` groups, make two visits in source order per group, and make
one final visit if `records & 1`. Both advance the same unsigned command
ordinal and circular cursor from zero. Each visit calls the selected record
recurrence, adds its result, then reads a command bit choosing a forward or
backward wrapped cursor step. Counts 0/1 exercise the no-group paths; odd
counts exercise the final visit. Grouping preserves the number and order of
record calls and volatile command reads; unsigned arithmetic cannot overflow
in this domain. The fixture guard is no proposed cap for Linux work.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`,
unrolling disabled. The visit helper always inlines; eight shared recurrence
bodies compile once, retaining their volatile writes. A C++ harness uses
the libbpf C API. One one-vCPU, 4-GiB KVM guest boots the canonical image
in place; stock verifier/JIT/budgets remain unchanged. Each entry loads once.
Native variants run separately in the same guest, untimed. Every valid count
0–bound runs with forward/backward/alternating/pseudorandom commands,
recurrence counts 0/112 and dominant targets 0/7. Actual inputs, permutations
and command bytes are retained. An independent single-step recurrence oracle
uses a signed circular position and emits all 0–255 counts once. Comparisons
cover valid guarded domains; above-bound return behavior is not executed.

Each admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches and checks sum, final observed and unchanged inputs,
count and commands. Extraction checks empty sentinels and oracle periodicity.
Final snapshots do not prove every volatile write, fault, concurrent mutation
or Linux behavior. No cycles, bounded-step re-entry, product change or WK gain.

**Result:** One KVM run, guest `Linux (none) 7.1.8 #10 SMP PREEMPT Tue
Oct 6 18:08:32 UTC 2026 x86_64`. [Stock admission](admission.csv):

| Visits/iteration | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---:|---:|---|---:|---:|---:|---:|
| 1 | 31 | admit | 359,921 | 12,616 | 401 | 45 |
| 2 | 31 | admit | 465,226 | 12,840 | 709 | 42 |
| 1 | 32 | admit | 658,361 | 21,053 | 461 | 52 |
| 2 | 32 | admit | 484,609 | 13,135 | 731 | 49 |
| 1 | 33 | reject | 1,000,001 | 32,627 | 436 | 60 |
| 2 | 33 | admit | 484,609 | 13,135 | 731 | 49 |

The one-visit bound-33 load returns -7/E2BIG and reports `BPF program is
too large. Processed 1000001 insn` against the unchanged 1,000,000 work
limit. Its stopped counters do not measure completion cost. Grouping adds
105,305 processed instructions at bound 31 but removes 173,752 at bound 32;
peak states rise by 308 and 270 respectively. Paired bounds 32 and 33 have
identical stock statistics. [Differences](proof-delta.csv) retain the stopped
bound-33 control as well as comparisons where both loads complete.

All 2,624 admitted BPF checks and 3,168 native checks match the independent
oracle. This includes 80 BPF and 96 native cases each at counts zero and one,
covering the grouped no-loop paths. The oracle emits 4,096 cases; rejected
BPF is never executed. See [checks](checks.csv), [native checks](native-checks.csv),
[oracle](oracle.csv) and [execution](execution.csv).

| Generated code | One visit | Two visits |
|---|---:|---:|
| Entry ELF bytes | 536 | 1,336 |
| Entry BPF slots / instructions | 67 / 63 | 167 / 158 |
| Entry conditional branches / direct call sites | 11 / 8 | 29 / 24 |
| Loaded program slots, including shared bodies | 659 | 759 |
| Loaded program JIT bytes | 3,872 | 4,330 |
| Entry JIT bytes | 328 | 786 |
| Compiler-reported entry frame bytes | 0 | 32 |
| Native entry bytes / branches / direct call sites | 289 / 10 / 8 | 697 / 28 / 24 |

Loaded/JIT measurements cover admitted variants only. Each visit still
executes one selected recurrence; grouping triples static call sites, not
executed calls for a given count. The eight shared recurrence frames remain
zero bytes. [Loop inspection](loop-code.csv) records four static stack loads
and four stores in each paired entry. The control advances a command-map
pointer; paired entries retain a 32-bit ordinal advanced by two and rebuild
command addresses. The group count decrements in 64 bits. Three dispatches
survive (two loop visits and the odd tail), with the same eight-target order
1,5,3,7,0,4,2,6 each. The odd tail retains its volatile command-byte load,
although its unused cursor update loses the direction branch. Optimized IR
has four switches: three target dispatches and one count-0/1 selection.
There is no likelihood metadata.

Within each form, all bound variants have the same layout and relocations.
Paired 32/33 entry bytes differ only at byte 68, the bound immediate; the
control differs at guard bytes 68/76. This is read-only comparison of ordinary
compiler output. Successful logs contain only 178-byte statistics. The rejected
control's detailed trace retains the guarded remaining-count range, so its
reported failure is verification work rather than a lost source bound.

**What it teaches:** Two-visit grouping admits the formerly rejected bound 33
with unchanged stock budgets, at the cost of 800 ELF bytes, 458 JIT bytes and
a 32-byte frame. Fewer source loop iterations do not uniformly reduce
verification work or retained states: bound 31 becomes more expensive and
both completed comparisons increase peak states. Grouping also changes
command addressing, ordinal width, guards, dispatch copies and spills; this
does not isolate a particular pruning cause or establish a generic Linux
lowering, runtime speedup or WK gain. A next small question is whether doing
an odd first visit before the paired loop changes these costs while keeping
the original visit order.

**Data/raw:** `results/proto-bpf-loop-paired-command-visits-20261010/`.
Sources, compiler output, KVM output, complete stock logs, public code dumps
and generated work are compressed; small CSVs sit beside this analysis.
Raw remains; byte-exact archived work retires only after the analysis and
CSVs are pushed. No canonical IR/BTF/image copy, kernel edit, bytecode rewrite
or whole-image batch. WK's guest helper transports this fixture only.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-command-visits/run.py --out results/proto-bpf-loop-paired-command-visits-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-command-visits/extract.py --out results/proto-bpf-loop-paired-command-visits-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-command-visits
python3 experiments/proto/archive/loops/bpf-loop-paired-command-visits/inspect-loops.py --out results/proto-bpf-loop-paired-command-visits-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-command-visits
```

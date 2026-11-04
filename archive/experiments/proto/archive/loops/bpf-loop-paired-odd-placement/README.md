# Odd first versus odd final visit around a paired loop

**Question:** Does an odd initial visit change stock verification work or
stack use compared with an odd final visit around the same two-visit loop?
The [preceding prototype](../bpf-loop-paired-command-visits/README.md)
admitted bound 33 with two-visit groups and an odd tail, at greater code and
stack cost than the one-visit countdown.

**Setup:** Six C entries capture `unsigned long records = data.records & 255`
once and return result zero for zero or above-bound counts. Bounds are
31/32/33. All count down `records >> 1` groups of two visits. Controls make
an odd final visit if `records & 1`. Pairs make an odd first visit instead,
advancing the cursor and command ordinal before the groups. Visits still
occur in original order 0 through count minus one. Each visit calls one
selected recurrence, adds its result, then reads a volatile command bit
choosing forward or backward wrapped cursor progress. Unsigned arithmetic
cannot overflow in this domain. Counts 0/1 cover the no-group paths; every
odd count covers the differing placement. This fixture guard is no proposed
cap for Linux work. Ordinary optimization determines the final code.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`,
unrolling disabled. The visit helper always inlines; eight shared recurrence
bodies compile once and retain their volatile writes. One one-vCPU, 4-GiB
KVM guest boots the canonical image in place; verifier/JIT/budgets remain
unchanged. A C++ harness uses the libbpf C API; each entry loads once.
Native variants run separately in the same guest, untimed. Every valid
count 0–bound runs with forward/backward/alternating/pseudorandom commands,
recurrence counts 0/112 and dominant targets 0/7. Actual inputs, permutations
and command bytes are retained. An independent single-step recurrence oracle
uses a signed circular position and emits every count 0–255 once. Execution
comparisons cover valid guarded domains; above-bound returns are not executed.

Each admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches and checks sum, final observed and unchanged inputs,
count and commands. Extraction checks empty sentinels and oracle periodicity.
Final snapshots do not prove every volatile write, fault, concurrent mutation
or Linux behavior. No cycles, re-entry costs, product change or WK gain.

**Result:** One KVM run on `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6
18:08:32 UTC 2026 x86_64`. All six [stock loads](admission.csv) admit:

| Odd visit | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|---:|---:|
| Final | 31 | 465,226 | 12,840 | 709 | 42 |
| First | 31 | 657,781 | 17,185 | 697 | 45 |
| Final | 32 | 484,609 | 13,135 | 731 | 49 |
| First | 32 | 805,239 | 20,675 | 681 | 48 |
| Final | 33 | 484,609 | 13,135 | 731 | 49 |
| First | 33 | 805,239 | 20,675 | 681 | 48 |

All statistics use the unchanged 1,000,000 processed-instruction limit.
[Paired differences](proof-delta.csv) show first placement adds 192,555
processed instructions/4,345 total states at bound 31, and 320,630/7,540
at bounds 32/33. Peak states fall by 12 and 50 respectively. Bounds 32 and
33 have identical statistics within each placement.

All 3,168 BPF and 3,168 native checks match the independent oracle, which
emits 4,096 cases. Counts zero and one each include 96 BPF and 96 native
checks, covering the no-group paths. See [checks](checks.csv),
[native checks](native-checks.csv), [oracle](oracle.csv) and
[execution](execution.csv). No timing was measured.

| Generated code | Odd final | Odd first |
|---|---:|---:|
| Entry ELF bytes | 1,336 | 1,296 |
| Entry BPF slots / instructions | 167 / 158 | 162 / 154 |
| Entry conditional branches / direct call sites | 29 / 24 | 29 / 24 |
| Loaded program slots, including shared bodies | 759 | 754 |
| Loaded program JIT bytes | 4,330 | 4,309 |
| Entry JIT bytes | 786 | 765 |
| Compiler-reported entry frame bytes | 32 | 16 |
| Static BPF stack loads / stores | 4 / 4 | 2 / 2 |
| Native entry bytes / branches / direct call sites | 697 / 28 / 24 | 641 / 27 / 24 |

The eight recurrence bodies remain shared and have zero-byte BPF frames.
Both placements retain a 64-bit group countdown, a 32-bit command ordinal
advanced by two and three eight-target dispatches, each ordered
1,5,3,7,0,4,2,6. Static call sites do not count executed recurrence calls:
each input still makes one selected call per visit.
[Saved code](loop-code.csv) shows final placement masking the even loop
ordinal with 254 and forming its next command index with OR 1. First
placement starts the loop ordinal at zero or one, uses 255 masks and adds
one for its second command index. Its initial cursor update remains useful
for later visits; the final placement's unused tail cursor update loses
the direction branch while retaining the volatile command-byte load.
Optimized IR contains four switches/four conditional branches for final
placement, versus three switches/five conditional branches for first.
Guards, live values, masks, spills and instruction layout also change.
There is no likelihood metadata.

Within each placement the bounds share layout and relocations. Final 32/33
bytes differ only at byte 68 (the guard bound), while first 32/33 differ at
guard bytes 76/84. This is read-only comparison of ordinary compiler output,
not bytecode rewriting or a claim of identical loaded/JIT bytes. Each
successful verifier log has only 178-byte statistics, without detailed states.

**What it teaches:** An odd first visit buys smaller code and half the frame
while increasing processed verification work and total states. Peak states
move in the opposite direction. Thus fewer spills and smaller text do not
predict cheaper stock verification, even when visits and iteration counts
agree. This paired source change does not isolate one pruning decision,
establish a runtime speedup or supply a generic Linux lowering/WK gain.
A next small question is whether widening only the first-placement command
ordinal changes this verification cost and frame size.

**Data/raw:** `results/proto-bpf-loop-paired-odd-placement-20261010/`.
Sources, compiler output, KVM output, full stock logs, public code dumps and
generated work are compressed; small CSVs sit beside this analysis. Raw
remains; byte-exact archived work retires only after the analysis and CSVs
are pushed. No canonical IR/BTF/image copy, kernel edit, bytecode rewrite
or whole-image batch. WK's guest helper transports this fixture only.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-odd-placement/run.py --out results/proto-bpf-loop-paired-odd-placement-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-odd-placement/extract.py --out results/proto-bpf-loop-paired-odd-placement-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-odd-placement
python3 experiments/proto/archive/loops/bpf-loop-paired-odd-placement/inspect-loops.py --out results/proto-bpf-loop-paired-odd-placement-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-odd-placement
```

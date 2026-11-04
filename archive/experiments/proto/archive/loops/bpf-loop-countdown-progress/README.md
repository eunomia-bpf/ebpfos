# Count-up versus countdown progress in a branching circular walk

**Question:** Does countdown progress change stock admission or verification
work while preserving every visit and command index? The
[preceding prototype](../bpf-loop-wide-guard-form/README.md) exhausted the
work budget at bound 33 despite retaining the wide captured count range.

**Setup:** Six ordinary C entries capture `unsigned long records =
data.records & 255` once and return zero for zero or above-bound counts.
At bounds 31/32/33, one form loops while `unsigned step < records`;
the other initializes `unsigned long left = records` and loops while
`left != 0`, decrementing left once per visit. Both increment the same
unsigned `step` once per visit, use it for command indexing and start the
unsigned circular cursor at zero. Per-visit command bits choose forward
or backward wrapped steps. The countdown's left value is positive before
every decrement; step cannot overflow in this count range. Visits,
command order, record calls and final values therefore agree.
Eight shared recurrence bodies perform volatile writes; body IR compiles
once. Progress representation is the paired source change. Ordinary
optimization determines final widths, control flow and register allocation.
This is a fixture contract, not a cap proposed for Linux work.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`,
unrolling disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM guest
boots the unchanged canonical image in place. Each entry loads once with
stock verifier/JIT/budgets unchanged. Native C variants run separately
from BPF, untimed, in the same guest. Every count 0–bound per variant runs
with forward/backward/alternating/pseudorandom commands, recurrence counts
0/112 and dominant targets 0/7. Actual inputs, permutations and command
bytes are retained. An independent single-step recurrence oracle sums
signed command steps and masks only at record reads; it emits all 0–255
counts once. Execution comparisons cover valid guarded domains;
above-bound return behavior is not executed.

Each admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches and checks sum, final observed and unchanged inputs,
count and commands. Extraction checks empty sentinels and oracle
periodicity. Final snapshots do not prove every volatile store, fault,
concurrent mutation or Linux behavior. No cycles, product change or WK gain.

**Result:** One KVM run on `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6
18:08:32 UTC 2026 x86_64`. [Admission](admission.csv) and
[paired differences](proof-delta.csv) record stock statistics:

| Progress | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---|---:|---:|---:|---:|
| Count-up | 31 | admit | 976,420 | 30,512 | 493 | 50 |
| Countdown | 31 | admit | 359,921 | 12,616 | 401 | 45 |
| Count-up | 32 | admit | 924,191 | 29,518 | 451 | 53 |
| Countdown | 32 | admit | 658,361 | 21,053 | 461 | 52 |
| Count-up | 33 | reject | 1,000,001 | 31,881 | 425 | 61 |
| Countdown | 33 | reject | 1,000,001 | 32,627 | 436 | 60 |

Both rejections report `BPF program is too large. Processed 1000001 insn`
against the unchanged 1,000,000 work limit, with load return -7/E2BIG.
Those stopped counters cannot compare the work needed to finish.
All 2,080 admitted BPF checks and 3,168 native checks match the independent
oracle; its 4,096 cases include counts above these guards as reference data.
Empty sentinel checks pass in all 64 BPF and 96 native zero-count cases.
See [checks](checks.csv), [native checks](native-checks.csv),
[oracle](oracle.csv) and [execution](execution.csv).

All six [ELF entries](elf.csv) have 536 bytes, 67 slots/63 instructions,
11 conditional branches and eight direct calls in order 1,5,3,7,0,4,2,6.
Each admitted program has 659 translated slots and 3,872 JIT bytes;
the entry uses 328 JIT bytes with 11 conditional branches/eight calls.
All 14 compiler-reported BPF frames use zero bytes. Native entries each
use 289 bytes/eight direct calls/10 conditional branches. No speed was timed.

[Saved loop instructions and traces](loop-code.csv) show count-up incrementing
`r8` and comparing `w8 < w7`. Countdown decrements `r7`, tests its 64-bit
value against zero and increments `r8`, an advancing command-map pointer.
LLVM promotes the countdown's command ordinal to i64 and removes its mask;
the count-up ordinal remains i32 with a mask in optimized IR, and code
generation rebuilds the command address each visit. Register use, instruction
placement and relocation offsets also change; paired ELF bytes and relocations
are unequal. The initial guard retains the same unsigned wide subtraction
predicate in both forms. Rejected bound-33 traces retain `R7` in 1–33 after
the guard; countdown's first loop continuation reduces it to 1–32, with the
command pointer advanced by one. Successful logs provide only 178-byte
statistics, so they supply no detailed state traces.

**What it teaches:** Countdown preserves the checked visits and final values,
and saves 616,499
processed instructions at bound 31 and 265,830 at bound 32, without reducing
code size or changing admission here. At bound 32 its peak states actually
rise by 10. Bounded countdown progress can still exhaust the work budget;
equal instruction counts do not predict verification cost. The paired source
change also changes induction width and command addressing, so these results
do not isolate a single comparison or a particular state-pruning cause.
They establish neither a general admission threshold nor Linux/WK coverage.
A next small question is whether deriving the command ordinal from
`records - left` changes this result while preserving the same countdown.

**Data/raw:** `results/proto-bpf-loop-countdown-progress-20261010/`.
Compiler output, sources, KVM output, complete stock logs, public code
and generated work are compressed; CSVs are adjacent to this analysis.
Raw remains; byte-exact archived work retires only after the analysis and
CSVs are pushed. No canonical IR/BTF/image copy, kernel edit, bytecode
rewrite or whole-image batch. WK's guest helper transports this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-countdown-progress/run.py --out results/proto-bpf-loop-countdown-progress-NEW
python3 experiments/proto/archive/loops/bpf-loop-countdown-progress/extract.py --out results/proto-bpf-loop-countdown-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-countdown-progress
python3 experiments/proto/archive/loops/bpf-loop-countdown-progress/inspect-loops.py --out results/proto-bpf-loop-countdown-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-countdown-progress
```

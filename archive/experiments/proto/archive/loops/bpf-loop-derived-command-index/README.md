# Command index derived from countdown progress

**Question:** Does deriving the command index as `records - left` change
stock admission or verification work compared with incrementing a separate
ordinal during the same countdown? The
[preceding prototype](../bpf-loop-countdown-progress/README.md) found that
countdown also changed command addressing, without isolating its cost.

**Setup:** Six C entries capture `unsigned long records = data.records & 255`
once and return result zero for zero or above-bound counts. Bounds are
31/32/33. All loop on `unsigned long left = records`, decrementing it once
per visit until zero. Controls increment a separate unsigned command ordinal;
paired entries calculate an unsigned-long ordinal `records - left` before
each visit. Both use its low eight bits, start the unsigned circular cursor
at zero, perform the same record call, then consume a command bit selecting
forward or backward wrapped progress. For the guarded domain, left is
positive before decrement, the derived ordinal equals visits so far, and
the separate ordinal cannot overflow. This fixture guard is no proposed
cap for Linux work. Ordinary optimization determines final code.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`,
unrolling disabled. Eight shared recurrence bodies compile once and perform
volatile writes; a C++ harness uses the libbpf C API. One one-vCPU, 4-GiB KVM
guest boots the canonical image in place. Verifier, JIT and budgets remain
unchanged. Each entry loads once; native variants execute separately in
the same guest, untimed. Every valid count 0–bound runs with four command
patterns (forward/backward/alternating/pseudorandom), two recurrence counts
(0/112), two dominant targets (0/7), and retained inputs/permutations.
An independent single-step recurrence oracle uses a signed circular position
and emits every count 0–255 once. Execution comparisons cover valid guarded
domains; above-bound return behavior is not executed.

Each admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches and checks sum, final observed and unchanged inputs,
count and commands. Extraction checks empty sentinels and oracle periodicity.
Final snapshots do not prove every volatile write, fault, concurrent mutation
or Linux behavior. No cycles, product change or WK admission gain.

**Result:** One KVM run, guest `Linux (none) 7.1.8 #10 SMP PREEMPT Tue
Oct 6 18:08:32 UTC 2026 x86_64`. Each pair has identical
[admission statistics](admission.csv); every [paired counter difference](proof-delta.csv)
is zero:

| Bound | Both forms | Processed instructions | Total states | Peak states | Max states/instruction |
|---:|---|---:|---:|---:|---:|
| 31 | admit | 359,921 | 12,616 | 401 | 45 |
| 32 | admit | 658,361 | 21,053 | 461 | 52 |
| 33 | reject | 1,000,001 | 32,627 | 436 | 60 |

Both bound-33 loads return -7/E2BIG and report `BPF program is too large.
Processed 1000001 insn` against the unchanged 1,000,000 work limit.
Their stopped counters do not measure the work needed to finish.
[Execution](execution.csv) records 2,080 admitted BPF checks and 3,168
native checks matching the independent oracle. All 64 BPF and 96 native
empty cases preserve the observed sentinel; the oracle emits 4,096 cases.
See [BPF checks](checks.csv), [native checks](native-checks.csv) and
[oracle](oracle.csv). No execution is claimed for rejected BPF forms.

All six [ELF entries](elf.csv) use 536 bytes, 67 slots/63 instructions,
11 conditional branches and eight direct calls ordered 1,5,3,7,0,4,2,6.
Admitted programs each use 659 translated slots and 3,872 JIT bytes;
their entries use 328 JIT bytes, 11 conditional branches and eight calls.
All 14 compiler-reported BPF frames are zero bytes. Native entries each
use 289 bytes, eight calls and 10 conditional branches. No speed was timed.

[Code inspection](index-code.csv) finds a subtract-and-mask expression in
derived optimized IR, with a countdown and no separate ordinal PHI.
The subtraction uses the captured raw load before its mask; masking the
difference to eight bits preserves the source modular index. Controls have
a promoted i64 increasing ordinal, with no command mask in optimized IR.
Despite those different IR forms, code generation gives both an advancing
command-map pointer: initialize `r8` at the command array, read its byte,
increment `r8`, decrement `r7` and test `r7 != 0` in 64 bits. There is no
per-visit subtraction in the BPF code. All 12 relocation records agree.
Paired unlinked bytes differ at exactly eight offsets, corresponding only
to swaps of independent writes at slots 10/11 (initial cursor and sum)
and 21/22 (updated cursor and sum). This is read-only comparison of ordinary
compiler outputs; neither loaded nor JIT bytes are claimed identical.

Both rejected traces narrow `R7` to 1–33 after the guard, then to 1–32 at
the first loop continuation while the command pointer advances by one.
Successful logs contain only 178-byte statistics, without detailed states.

**What it teaches:** Computing an index from remaining work did not retain
that computation in BPF or remove the generated pointer induction. It
changed neither measured stock work nor admission in this fixture. Different
optimized IR can converge to the same progress and addressing operations,
so a source expression does not isolate the runtime or verification cost
of subtraction. This supplies no general cutoff, state-pruning explanation,
Linux lowering or WK gain. A next small question is whether grouping two
visits per countdown step changes the bound-33 rejection while preserving
command order and volatile writes.

**Data/raw:** `results/proto-bpf-loop-derived-command-index-20261010/`.
Sources, compiler output, KVM output, full stock logs, public code dumps and
generated work are compressed; small CSVs sit beside this analysis. Raw
remains; byte-exact archived work retires only after analysis and CSVs are
pushed. No canonical IR/BTF/image copy, kernel edit, bytecode rewrite or
whole-image batch. WK's guest helper transports this fixture only.

```sh
python3 experiments/proto/archive/loops/bpf-loop-derived-command-index/run.py --out results/proto-bpf-loop-derived-command-index-NEW
python3 experiments/proto/archive/loops/bpf-loop-derived-command-index/extract.py --out results/proto-bpf-loop-derived-command-index-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-derived-command-index
python3 experiments/proto/archive/loops/bpf-loop-derived-command-index/inspect-code.py --out results/proto-bpf-loop-derived-command-index-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-derived-command-index
```

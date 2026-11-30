# Thirty-two-step grouping removes this loop

**Question:** With thirty-two-step groups and a main count of 0–1, does LLVM
remove the loop, and how does the extra remainder branch change proof work?

**Setup:** Eight programs: sixteen/thirty-two steps per group × ascending
caller masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global
linkage. Both source loops use a 32-bit countdown, two 64-bit scalar
arguments and one shared call. Count is `n & 63`; group counts are 0–3 or
0–1. Each step is unsigned `x = x * 1664525 + 1013904223`. Thirty-two-step
remainder handling uses 16/8/4/2/1 bits; the control uses 8/4/2/1.
Every source-defined step remains. Noinline; source loop unrolling disabled.
Masks define toy semantics, not Linux limits.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes getpid
and compares against a native single-step recurrence on the same inputs.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each). Each covers all thirty-two remainders: 576 each for 0–1, 320 for
2–3, 192 for 4–7, 96 for 8–15, 64 for 16–23 and 32 for 24–31.
Inputs include zero counts, large raw counts/selectors and four seeds;
input fields remain unchanged. Each thirty-two-step program executes its
main group on 512 comparisons; sixteen-step controls have 1,152
nonzero-group comparisons.

| Linkage / caller masks | Processed instructions, sixteen → thirty-two | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 192 → 186 | 20/18 → 17/16 | 4 → 4 |
| Static / descending | 201 → 165 | 19/19 → 15/15 | 3 → 1 |
| Global / either | 134 → 124 | 12/12 → 10/10 | 1 → 0 |

Processed work falls **3.1–17.9%**. The reported global maximum of zero is
copied from the complete stock log. Callee slots grow **46→51**,
emitted/translated program **108→113**, JIT bytes **526→556**.
No stock limit reached (processed limit 1,000,000). All four named globals
verify independently; complete logs are 101/169 bytes for static/global.
`rc=0` establishes success despite stale saved errno 22. Cycles and
verification time are unmeasured.

The thirty-two-step optimized function has **six scalar selects, no PHIs
and no IR branches**. Its BPF has six forward conditional branches and
**zero backward jumps**, versus one backward jump and an i32 countdown in
the sixteen-step control. LLVM replaces the optional main group with a
`count & 32` branch, folding its arithmetic to multiplier
-4842297668175259519 and addend -4635775983089369952 in signed IR notation;
arithmetic wraps modulo 2^64. The main prefix shrinks 14→10 slots, while
the added sixteen-step tail costs nine slots, giving five extra overall.
Caller bytes match across grouping before relocation; static/global callee
pairs match; loaded callee bytes match emitted.

**What it teaches:** Disabling source unrolling does not retain a loop that
can execute at most once. This result measures admission of code without a loop for
the thirty-two-step cases, alongside the retained sixteen-step loops; it
cannot establish improved verifier loop analysis. Inspect the optimized
function and actual BPF before interpreting a loop experiment.
[Lesson](../../../../../archive/lessons/px2-loop-thirtytwo.md).
This extends [sixteen-step grouping](../loop-sixteen/analysis.md); grouping,
arithmetic folding and control-flow simplification are measured together.
No generic lowering for effectful Linux loops or WK gain is established.

**Data/raw:** [results.csv](results.csv), eight rows/6,503 bytes, records
verdicts, proof counts, sizes, IR widths/selects/branches/constants, BPF
backward jumps, byte comparisons and all thirty-two remainder counts.
[results/proto-loop-thirtytwo-20261010/](../../../../../results/proto-loop-thirtytwo-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Initial and final report extractors are retained. Build originals remain
until analysis/CSV push; compressed evidence remains thereafter. Canonical
inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/loops/loop-thirtytwo/run.py --out results/proto-loop-thirtytwo-NEW
python3 experiments/proto/archive/loops/loop-thirtytwo/extract.py --out results/proto-loop-thirtytwo-NEW --csv experiments/proto/archive/loops/loop-thirtytwo/results.csv
```

**Next:** Does widening source/caller counts to 0–127 restore the
thirty-two-step loop and reverse its proof-work savings?

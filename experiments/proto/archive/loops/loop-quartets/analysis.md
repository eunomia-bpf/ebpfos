# Four recurrence steps reduce proof work and enlarge the remainder path

**Question:** Does grouping four recurrence steps instead of two reduce
stock proof work enough to offset extra remainder handling and code size?

**Setup:** Eight programs: two/four steps per group × ascending caller
masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global linkage.
Both use a 32-bit countdown, two 64-bit scalar arguments, and one shared
call. The source count is explicitly `n & 63`; group counts are 0–31 or
0–15. Each step is unsigned `x = x * 1664525 + 1013904223`.
The quartet tail applies two steps for `count & 2`, then one for `count & 1`;
the paired tail applies only the latter. All source-defined steps remain.
These masks define toy semantics, not Linux limits. Noinline; unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes
getpid and compares against a native single-step recurrence.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each). Every case covers remainders 0/1/2/3 with 1,152/1,152/896/896 inputs,
including zero counts, large raw inputs and four seeds. Input fields remain
unchanged. Native matches include 2,400 nonzero quartet-group cases each.

| Linkage / caller masks | Processed instructions, paired → quartet | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 330 → 247 | 22/22 → 21/21 | 5 → 7 |
| Static / descending | 322 → 212 | 19/19 → 16/16 | 4 → 3 |
| Global / either | 259 → 176 | 11/11 → 11/11 | 3 → 2 |

Processed work falls **25–34%**, while callee slots grow **19→28**,
emitted/translated program slots **81→90**, and JIT bytes **408→448**.
The ascending static maximum states/instruction increases despite lower
aggregate work. No stock limit reached (processed limit 1,000,000).
All four named globals verify independently; complete logs 101/169 bytes
for static/global. `rc=0` establishes success despite stale saved errno 22.
Cycles and verification time unmeasured, so no runtime trade-off is established.

LLVM retains i32 countdowns and folds each quartet into one 64-bit multiply
and add: multiplier 296701739740555153, addend -1306000561438895308 as
signed IR notation for the unsigned modular value. The two-step remainder
uses the paired constants. Both main loops still execute the same five BPF
instructions per continuing iteration; the extra tail contributes nine slots.
Caller bytes match across grouping before relocation; static/global callee
pairs match; loaded callee bytes match emitted. Grouping and arithmetic
folding are measured together.

**What it teaches:** Wider groups trade smaller loop counts for larger
remainder code; lower processed work need not lower every state statistic.
[Lesson](../../../../../archive/lessons/px2-loop-quartets.md). This pure recurrence
control extends [pairing](../loop-pairing/analysis.md); it establishes no generic
lowering for effectful Linux loops, product change or WK admission gain.

**Data/raw:** [results.csv](results.csv), eight rows/3,692 bytes, records
verdicts, proof counts, sizes, IR widths/constants, generated progress/tests,
byte comparisons and all remainder coverage.
[results/proto-loop-quartets-20261010/](../../../../../results/proto-loop-quartets-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Originals retained until analysis/CSV push; compressed evidence retained
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/loops/loop-quartets/run.py --out results/proto-loop-quartets-NEW
python3 experiments/proto/archive/loops/loop-quartets/extract.py --out results/proto-loop-quartets-NEW --csv experiments/proto/archive/loops/loop-quartets/results.csv
```

**Next:** Does grouping eight steps continue reducing proof work, or does
handling the three remainder bits erase the benefit?

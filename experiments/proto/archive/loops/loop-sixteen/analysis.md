# Sixteen-step groups can increase verifier work

**Question:** Does grouping sixteen steps reduce stock proof work when the
main countdown is 0–3, or does the fourth remainder bit erase the benefit?

**Setup:** Eight programs: eight/sixteen steps per group × ascending caller
masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global linkage.
Both retain a 32-bit countdown, two 64-bit scalar arguments and one shared
call. Source count is `n & 63`; group counts are 0–7 or 0–3. Each step is
unsigned `x = x * 1664525 + 1013904223`. Sixteen-step remainder handling
uses the 8/4/2/1 bits; the eight-step control uses 4/2/1. Every source-defined
step remains. Masks define toy semantics, not Linux limits. Noinline;
unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes getpid
and compares against a native single-step recurrence on the same inputs.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each). Each covers all sixteen remainders: 640/640/384/384,
256 each for 4–7 and 128 each for 8–15. Counts include zero and large raw
inputs; four seeds are used and input fields remain unchanged. Each
sixteen-step program has 1,152 nonzero-group comparisons; eight-step
controls have 1,728.

| Linkage / caller masks | Processed instructions, eight → sixteen | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 220 → 192 | 20/19 → 20/18 | 4 → 4 |
| Static / descending | 178 → 201 | 17/17 → 19/19 | 2 → 3 |
| Global / either | 139 → 134 | 11/11 → 12/12 | 1 → 1 |

Ascending static work falls **12.7%** and global work **3.6%**, but reversed
static work rises **12.9%**. Callee slots grow **37→46**,
emitted/translated program **99→108** and JIT bytes **487→526**.
No stock limit reached (processed limit 1,000,000). All four named globals
verify independently; complete logs are 101/169 bytes for static/global.
`rc=0` establishes success despite stale saved errno 22. Cycles and
verification time are unmeasured.

LLVM retains i32 countdowns and folds sixteen steps to one 64-bit
multiply/add: multiplier 3126239871364105281, addend -5684667480681302960
(the latter printed in signed IR notation; arithmetic wraps modulo 2^64).
Both continuing main loops still execute five BPF instructions. The extra
eight-step remainder branch adds nine slots with the eight-step control's
folded constants. Caller bytes match across grouping before relocation;
static/global callee pairs match; loaded callee bytes match emitted.
Grouping, arithmetic folding and remainder control flow are measured together.

**What it teaches:** The preceding [eight-step result](../loop-octets/analysis.md)
does not extrapolate to monotonically decreasing proof work. A smaller
main count and unchanged per-iteration instruction count can coexist with
more verifier work and states. Aggregate counts do not establish which
individual pruning decision caused the reversal.
[Lesson](../../../../../archive/lessons/px2-loop-sixteen.md).
This pure scalar control establishes no generic lowering for effectful
Linux loops, product change or WK admission gain.

**Data/raw:** [results.csv](results.csv), eight rows/5,354 bytes, records
verdicts, proof counts, sizes, IR widths/constants, generated progress/tests,
byte comparisons and all sixteen remainder counts.
[results/proto-loop-sixteen-20261010/](../../../../../results/proto-loop-sixteen-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Originals retained until analysis/CSV push; compressed evidence retained
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/loops/loop-sixteen/run.py --out results/proto-loop-sixteen-NEW
python3 experiments/proto/archive/loops/loop-sixteen/extract.py --out results/proto-loop-sixteen-NEW --csv experiments/proto/archive/loops/loop-sixteen/results.csv
```

**Next:** With thirty-two-step groups and a main count of 0–1, does LLVM
remove the loop, and how does the extra remainder branch change proof work?

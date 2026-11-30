# Eight-step groups retain a smaller proof-work benefit

**Question:** Does grouping eight steps continue reducing stock proof work,
or does handling the three remainder bits erase the benefit?

**Setup:** Eight programs: four/eight steps per group × ascending caller
masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global linkage.
Both keep a 32-bit countdown, two 64-bit scalar arguments and one shared
call. Source count is `n & 63`; group counts are 0–15 or 0–7. Each step is
unsigned `x = x * 1664525 + 1013904223`. The eight-step tail tests `count & 4`, `count & 2` and `count & 1`
for four/two/one steps; the four-step tail handles only the latter two.
Every source-defined step remains. Masks define toy semantics, not Linux
limits. Noinline; unrolling disabled.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes
getpid and compares against a native single-step recurrence.

**Result:** All eight loaded and matched **32,768 native cases** (4,096
each). Each covers remainders 0–7 with 768/768/512/512/384/384/384/384 inputs,
including zero counts, large raw inputs and four seeds. Input fields remain
unchanged. Each eight-step program has 1,728 nonzero-group comparisons.

| Linkage / caller masks | Processed instructions, four → eight | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 247 → 220 | 21/21 → 20/19 | 7 → 4 |
| Static / descending | 212 → 178 | 16/16 → 17/17 | 3 → 2 |
| Global / either | 176 → 139 | 11/11 → 11/11 | 2 → 1 |

Processed work falls **11–21%**; the preceding two-to-four control saved
25–34%. Remainder handling still adds nine slots: callee **28→37**,
emitted/translated program **90→99**; JIT bytes grow **448→487**.
Reversed statics increase total/peak states despite lower processed work.
No stock limit reached (processed limit 1,000,000). All four named globals
verify independently; complete logs 101/169 bytes for static/global.
`rc=0` establishes success despite stale saved errno 22. Cycles and
verification time unmeasured, so no execution speedup is established.

LLVM retains i32 countdowns and folds eight steps to one 64-bit multiply
and add, with multiplier 3221403897466257441 and addend 747119326348795816.
Both main loops still execute the same five BPF instructions per continuing
iteration; the added four-step tail uses the preceding quartet constants.
Caller bytes match across grouping before relocation; static/global callee
pairs match; loaded callee bytes match emitted. Grouping, arithmetic folding
and remainder control flow are measured together.

**What it teaches:** The remainder does not erase the measured proof-work
benefit here, but the reduction shrinks while another nine slots are added.
Fewer processed instructions do not imply fewer total states.
[Lesson](../../../../../archive/lessons/px2-loop-octets.md).
This extends [four-step grouping](../loop-quartets/analysis.md); it establishes
no generic lowering for effectful Linux loops, product change or WK gain.

**Data/raw:** [results.csv](results.csv), eight rows/4,400 bytes, records
verdicts, proof counts, sizes, IR widths/constants, generated progress/tests,
byte comparisons and all eight remainder counts.
[results/proto-loop-octets-20261010/](../../../../../results/proto-loop-octets-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Originals retained until analysis/CSV push; compressed evidence retained
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/loops/loop-octets/run.py --out results/proto-loop-octets-NEW
python3 experiments/proto/archive/loops/loop-octets/extract.py --out results/proto-loop-octets-NEW --csv experiments/proto/archive/loops/loop-octets/results.csv
```

**Next:** Does grouping sixteen steps reduce proof work further when the
main countdown is only 0–3, or does the fourth remainder bit dominate?

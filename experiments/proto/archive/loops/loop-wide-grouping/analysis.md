# Larger groups have mixed proof costs with both loops retained

**Question:** At the same 0–127 bound, does sixteen-versus-thirty-two
step grouping reduce stock proof work when both generated functions retain loops?

**Setup:** Eight programs: sixteen/thirty-two steps per group × ascending
caller masks `[65,67,71,79,87,95,111,127]` or reversed masks × static/global
linkage. Every callee uses `n & 127`, two 64-bit scalar arguments, a 32-bit
countdown and one shared call. Each step is unsigned
`x = x * 1664525 + 1013904223`. Main group counts are 0–7 or 0–3;
remainders use 8/4/2/1 or 16/8/4/2/1 bits. Noinline; unrolling disabled.
Every defined step remains. Masks define toy semantics, not Linux limits.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes getpid
and compares each variant against a native single-step recurrence on
identical inputs: counts 0–127 and large complementary counts/selectors,
with four seeds. Caller masks and count semantics are identical across grouping.

**Result:** All eight loaded and matched **65,536 native cases** (8,192
each), preserving input fields. Every program reaches count 127, includes
4,096 counts above 63 and covers all thirty-two remainder values.
Sixteen-step group counts 0–7 have 2,944/640/384/128 comparisons repeated
twice; thirty-two-step counts 0–3 have 3,584/512/3,584/512.

| Linkage / caller masks | Processed instructions, sixteen → thirty-two | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 275 → 280 | 25/25 → 26/24 | 4 → 4 |
| Static / descending | 233 → 212 | 19/19 → 19/17 | 3 → 4 |
| Global / either | 152 → 141 | 12/12 → 13/13 | 1 → 1 |

Ascending static work rises **1.8%**; reversed static work falls **9.0%**
and global work **7.2%**. Callee slots grow **46→55**, emitted/translated
program **108→117**, JIT bytes **526→565**. No stock limit reached
(processed limit 1,000,000). All four named globals verify independently;
complete logs are 101/169 bytes for static/global. `rc=0` establishes
success despite stale saved errno 22. Cycles and verification time unmeasured.

Both callees retain i64/i32/i64 PHIs, two IR branches, an i32 decrement and
one BPF backward jump. Both continuing main iterations use five BPF
instructions. LLVM folds each group to one 64-bit multiply/add; the main
prefix remains fourteen slots. The added sixteen-step remainder branch
costs nine slots, with four→five scalar selects in optimized IR.
Caller bytes match across grouping before relocation; static/global callee
and caller pairs match; all loaded callee bytes match emitted.

**What it teaches:** The earlier [0–63 grouping result](../loop-thirtytwo/analysis.md)
included loop elimination. With both loops retained at a common wider
bound, larger groups have a mixed benefit: ascending static work increases,
while reversed static and global work decrease. Lower processed work still
coexists with more global states and a higher reversed-static maximum.
[Lesson](../../../../../archive/lessons/px2-loop-wide-grouping.md).
This closes the comparison left open by [bound widening](../loop-thirtytwo-wide/analysis.md).
Grouping, folded arithmetic and remainder control flow are measured together;
aggregate counts do not identify individual pruning decisions. Pure scalar
comparisons establish no generic lowering for effectful Linux loops or WK gain.

**Data/raw:** [results.csv](results.csv), eight rows/7,386 bytes, records
verdicts, proof counts, sizes, source bounds, IR/BPF loop form, byte
comparisons, remainder coverage, maximum counts and all eight group totals.
[results/proto-loop-wide-grouping-20261010/](../../../../../results/proto-loop-wide-grouping-20261010):
~5.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Build originals remain until analysis/CSV push; compressed evidence remains
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/loops/loop-wide-grouping/run.py --out results/proto-loop-wide-grouping-NEW
python3 experiments/proto/archive/loops/loop-wide-grouping/extract.py --out results/proto-loop-wide-grouping-NEW --csv experiments/proto/archive/loops/loop-wide-grouping/results.csv
```

**Next:** If every step writes a volatile field, does grouping retain a
proof-work benefit without LLVM's arithmetic folding?

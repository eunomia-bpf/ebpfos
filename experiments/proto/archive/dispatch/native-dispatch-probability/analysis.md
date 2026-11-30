# A probability hint disappeared before native dispatch generation

**Question:** Will a numeric-switch probability hint create a dominant-target
shortcut, and does it help? This follows [the target-position control](../native-dispatch-hot-position/analysis.md).

**Setup:** Native user-space Clang 18.1.3 O2/static x86 code, one-vCPU/4-GiB
KVM on unchanged canonical Linux 7.1.8 #10 (Oct 6 build). Plain entries switch
on the selected target; hinted entries first assign
`selected = __builtin_expect_with_probability(selected, 0, 0.890625)`.
Both compile with `-fno-jump-tables`, then link without LTO. Each style's eight
noinline recurrence bodies compile once and serve both entries at the same
guest addresses. Styles inline eight arithmetic steps or call a common
eight-step helper, with inline 4/2/1 tails. Every update writes a volatile field.
No BPF load, verifier invocation or jump-table comparison in this prototype.

Each batch has 256 records, 228 for the dominant target and four for each
other target. `hot0` matches the source expectation; `hot7` swaps selectors
0/7, so target 0 occurs only four times. Four seeds occur equally within every
target. Counts 0/15/112 give identical steps/batch 0/3,840/28,672 and shared
helper calls 0/256/3,584 across workloads (source accounting). Source counts,
seeds and permutation indices match; target constants change output values,
so each workload has its own independent single-step oracle.

For 101 trials/count, all 16 variants rotate within a trial. Replayed history
runs the timed permutation four times before timing it; fresh runs four other
permutations first. Complete tables restore outside every window. Same
Fisher–Yates indices apply to both workloads; seed
`0x72616e646f6d0301 + cohort * 101 + trial`. Fresh specifies immediate history,
not globally unseen input or cleared hardware state. Hardware cycles cover
task user/kernel execution excluding hypervisor time; TSC ticks are separate.
One empty-call baseline/trial cancels in every paired contrast. Host
contention, frequency, affinity and scheduling remain uncontrolled.

**Result:** All **4,848 timed native batches** matched sums, final fields and
unchanged inputs; `rc=0`, BPF loads zero. Separate host compiler diagnostics
on the same entry sources show:

| Per style | Plain | Hinted |
|---|---:|---:|
| Initial IR probability intrinsics | 0 | 1, probability 0.890625 |
| Optimized IR branch-weight records | 0 | 0 |
| Unlinked entry text | 221 bytes | Identical 221 bytes |
| Relocations | 9 | Identical 9 |
| Linked conditional branches | 9 | 9 |

Each retains eight static direct call sites, no indirect jumps and three
pushes/pops. The context and batch loop count toward branch totals. Target 0
still passes three not-taken dispatch conditions; target 7 passes three taken
conditions. No one-test shortcut appeared. This describes this **assignment
before a numeric switch**, not all probability-hint forms or LLVM targets.
Initial IR retained `llvm.expect.with.probability.i64`; it is absent from
optimized IR and no branch weights survive. The exact pass/reason is not
isolated. Unlinked text and relocations match, but linked entry addresses
and call displacements differ; the two sites are 224 bytes apart per style.

Paired hinted-minus-plain hardware cycles/record, median [middle half],
101 pairs/cell. “Hinted” names the source variant, not retained profile data:

| Count | Dominant target | History | Inline | Shared |
|---|---|---|---:|---:|
| 0 | 0 | Replayed | −0.848 [−1.227, −0.402] | −1.789 [−2.324, −1.414] |
| 0 | 0 | Fresh | −0.855 [−1.723, +0.234] | −1.480 [−2.105, −0.730] |
| 0 | 7 | Replayed | −0.145 [−0.535, +0.348] | −0.723 [−1.297, −0.156] |
| 0 | 7 | Fresh | −0.078 [−0.738, +1.363] | −0.566 [−1.086, +0.969] |
| 15 | 0 | Replayed | +0.055 [−0.465, +0.633] | +0.113 [−0.453, +0.730] |
| 15 | 0 | Fresh | +0.109 [−1.004, +1.551] | +0.188 [−1.055, +1.270] |
| 15 | 7 | Replayed | −0.375 [−0.883, +0.141] | +0.105 [−0.422, +0.539] |
| 15 | 7 | Fresh | +0.270 [−0.875, +2.051] | +0.410 [−0.332, +1.621] |
| 112 | 0 | Replayed | −0.125 [−5.699, +2.043] | +0.469 [−1.680, +2.957] |
| 112 | 0 | Fresh | −0.316 [−1.828, +1.812] | +0.062 [−2.016, +2.566] |
| 112 | 7 | Replayed | −0.273 [−3.754, +1.887] | −0.078 [−2.473, +1.730] |
| 112 | 7 | Fresh | −0.301 [−3.945, +3.258] | +0.441 [−1.582, +4.457] |

Four zero-step middle halves are negative despite unchanged emitted code;
all 15/112-step middle halves cross zero. These are site/window observations,
not a measured probability-hint optimization. Mismatch contrasts in CSV
compare wrong versus matching **source** expectations; neither retained weights.

All **183 negative adjusted-cycle samples**, zero negative adjusted TSC samples
and every outlier remain, without filtering, scaling or timed-variant
multiplexing. For small/hot0/replayed/hint/inline trial 40, 22,696 cycles minus
a 500,464-cycle baseline gives −477,768 adjusted cycles, not negative work.
Common baselines cancel algebraically; separate windows still have noise.
Clocksource was unobserved. Quartiles are descriptive, not confidence intervals.

**What it teaches:** Check whether a hint survives and changes actual code
before attributing timing to it. This form emitted an intrinsic, then lost
it without retaining weights, and produced no shortcut. Different entry
locations/history can accompany timing differences with equal unlinked text;
no cache/prediction cause is isolated. No general hint/dispatch policy, BPF
JIT gap, Linux-function speed or WK gain follows. Permutations/selectors are
workload variations, not authorized kernel transformations; aggregate checks
do not establish every dynamic store or concurrent observation.
[Lesson](../../../../../archive/lessons/px2-native-dispatch-probability-loss.md).

**Data/raw:** [samples.csv](samples.csv) (4,848 rows), [inputs.csv](config.csv)
(1,536), [permutations.csv](permutations.csv) (303), [results.csv](results.csv)
(48), [warmup.csv](warmup.csv) (24), [dispatch.csv](dispatch.csv) (24),
[sharing.csv](sharing.csv) (24), [mismatch.csv](mismatch.csv) (12),
[identity.csv](identity.csv) (24), [functions.csv](functions.csv) (21),
[ir.csv](ir.csv) (four), [frontend.csv](frontend.csv) (four),
[code.csv](code.csv) (two), [execution.csv](execution.csv) (one):
**752,172 bytes** collectively below 1 MB. Timed hex pairs name source
records 0–255 in both input tables; all five orders/trial are retained in raw.

Raw: [results/proto-native-dispatch-probability-20261010/](../../../../../results/proto-native-dispatch-probability-20261010),
**2,827,748 bytes in 62 compressed files**, including six timed-fixture sources,
commands/objects/loader, complete KVM serial/archive, all results, linked
code, optimized IR and post-run compiler-diagnostic sources/initial IR.
Derived uncompressed files retire only after analysis/extracts are pushed;
compressed evidence remains. Canonical image stays in place. The existing
KVM transport carries only this native fixture; its ELF carrier argument is
ignored. One small KVM run, no whole-image batch, product or kernel edits.

```sh
python3 experiments/proto/archive/dispatch/native-dispatch-probability/run.py --out results/proto-native-dispatch-probability-NEW
python3 experiments/proto/archive/dispatch/native-dispatch-probability/extract.py --out results/proto-native-dispatch-probability-NEW --csv-dir experiments/proto/archive/dispatch/native-dispatch-probability
python3 experiments/proto/archive/dispatch/native-dispatch-probability/inspect.py --out results/proto-native-dispatch-probability-NEW --csv-dir experiments/proto/archive/dispatch/native-dispatch-probability
python3 experiments/proto/archive/dispatch/native-dispatch-probability/compare.py --out results/proto-native-dispatch-probability-NEW --csv-dir experiments/proto/archive/dispatch/native-dispatch-probability
```

**Next:** Does a Boolean dominant-target guard retain probability weights
and produce a measured shortcut with the same closed-set fallback?

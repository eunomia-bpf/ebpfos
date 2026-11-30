# One dominant target changed the native dispatch comparison

**Question:** Does concentrating a closed eight-target workload on one caller
change branch-tree versus jump-table cost under replayed and different warmup
orders? This follows [the common-body dispatch control](../native-dispatch-warmup/analysis.md).

**Setup:** Native user-space Clang 18.1.3 O2/static x86 code in one-vCPU/4-GiB
KVM, unchanged canonical Linux 7.1.8 #10 (Oct 6 build). Four entries combine
default switch / `-fno-jump-tables` dispatch with inline / shared eight-step
loop bodies. Each style's eight noinline recurrences compile once; both
entries call those exact functions. All distributions use these same four
entries and the same guest code addresses. No BPF load or verifier invocation.

Each batch contains 256 records with fixed count 0, 15 or 112. Uniform use
has 32 records per effective caller; `hot0` has 228 records for target 0 and
four for each of targets 1–7: **89.0625%** for target 0. Four seeds occur
equally within every target. Source record positions have identical counts
and seeds across distributions; only selectors change. Five Fisher–Yates
permutations per trial apply identically to both source tables, so even the
timed seed order matches. Counts mask to 127; every arithmetic update writes
a volatile field. Steps/batch are 0/3,840/28,672; shared helper calls are
0/256/3,584 in both distributions (source accounting, not an event counter).
Selector-specific constants change output values; each distribution has its
own independent single-step oracle.

In each of 101 trials per count, `replayed` runs the timed permutation four
times before timing it; `fresh` runs four other permutations first. Complete
tables restore outside every warmup/timed window. All 16 variants rotate
within a trial. Permutation seed: `0x72616e646f6d0301 + cohort * 101 + trial`.
Fresh describes immediate history; predictors/caches are not cleared, and
preceding variants may already have executed that timed order. Hardware CPU
cycles cover task user/kernel execution, excluding hypervisor time; TSC ticks
are separate. One empty-call baseline per trial cancels in every paired
comparison. Native build units link without LTO. Host contention, affinity,
frequency and scheduling are uncontrolled.

**Result:** All **4,848 timed batches** matched sums, final fields and unchanged
inputs; `rc=0`, BPF loads zero. Linked disassembly/guest addresses confirm the
common bodies. Default entries: 160 symbol-text bytes, one indirect jump,
two conditional branches, five pushes/four pops. Tree entries: 221 bytes,
zero indirect jumps, nine conditional branches, three pushes/three pops.
Each has eight static direct call sites. Counts include context/batch control;
text excludes jump-table data/alignment. One table push is alignment storage.
Target 0 still passes three dispatch conditions in the tree, all not taken;
this compiler did not create a one-test hot-target shortcut. Inline recurrences
are 425 bytes each; shared recurrences 258 each plus a 168-byte helper.

The change in dispatch cost is computed **per trial** as
`(tree − table)hot0 − (tree − table)uniform`, in cycles/record.
Cells are median [middle half]; positive pairs out of 101:

| Count | Warmup | Inline | Shared |
|---|---|---|---|
| 0 | Replayed | −7.293 [−8.488, −6.121]; 10 | −1.098 [−3.016, +0.445]; 33 |
| 0 | Fresh | +3.680 [−11.020, +6.328]; 66 | +0.477 [−12.914, +3.746]; 53 |
| 15 | Replayed | −4.184 [−5.934, −1.910]; 17 | +4.602 [+1.387, +6.605]; 78 |
| 15 | Fresh | +2.078 [−10.734, +6.633]; 60 | +4.207 [−8.512, +7.098]; 70 |
| 112 | Replayed | +20.969 [+17.445, +22.973]; 86 | +3.770 [+1.465, +7.449]; 82 |
| 112 | Fresh | +7.559 [−8.387, +11.453]; 68 | −7.754 [−13.375, −4.738]; 18 |

For 112 steps, the underlying tree-minus-table comparisons are:

| Style / history | Uniform | Hot target 0 |
|---|---:|---:|
| Inline / replayed | −25.172 [−26.730, −24.160] | −4.094 [−5.371, −3.176] |
| Shared / replayed | −6.891 [−8.434, −5.613] | −3.238 [−4.914, −2.219] |
| Inline / fresh | −11.406 [−13.680, +2.438] | −3.238 [−4.344, −2.223] |
| Shared / fresh | +5.055 [+3.562, +7.789] | −2.602 [−4.156, −0.254] |

Concentrating the workload reduces the replayed inline tree advantage, while
fresh shared execution switches from a tree penalty to a tree advantage
through the middle half. This is not universal “hot is faster”: replayed
112-step inline tree execution itself rises by +2.078 cycles/record
[+1.211, +3.758], while the table falls by −18.930 [−20.406, −16.891].
All other dispatch, warmup, sharing and frequency comparisons remain in CSVs.

All **67 negative adjusted-cycle samples**, zero negative adjusted TSC samples
and all outliers remain; no filtering, perf scaling or timed-variant
multiplexing. For example, small/hot0/fresh/tree/inline trial 17 measures
23,588 cycles against a 94,985 baseline: −71,397 adjusted cycles, not negative
work. Common baselines cancel algebraically; separate windows remain noisy.
Clocksource was unobserved. Quartiles are descriptive, not confidence intervals.

**What it teaches:** Uniform target counts do not price skewed dispatch, even
with unchanged code. Frequency changes the weighting of branch paths and
callee constants/addresses, and can change the comparison in either direction.
This experiment isolates neither branch prediction nor cache effects. Dispatch
entries still differ in layout, frames, registers and loop code; the hot
identity is specifically target 0. No general dispatch/placement policy, BPF
JIT gap, kernel-function speed or WK gain follows. Changing selectors and
permuting volatile records are workload variations, not authorized source
transformations; aggregate checks do not establish every dynamic store or
concurrent observation. [Lesson](../../../../../archive/lessons/px2-native-dispatch-target-skew.md).

**Data/raw:** [samples.csv](samples.csv) (4,848 rows), [inputs.csv](config.csv)
(1,536), [permutations.csv](permutations.csv) (303), [results.csv](results.csv)
(48), [warmup.csv](warmup.csv) (24), [dispatch.csv](dispatch.csv) (24),
[sharing.csv](sharing.csv) (24), [skew.csv](skew.csv) (12),
[frequency.csv](frequency.csv) (24), [functions.csv](functions.csv) (21),
[execution.csv](execution.csv) (one): **762,685 bytes** collectively below
1 MB. Each `timed` hex pair names a source record 0–255 in both distributions.
Raw: [results/proto-native-dispatch-skew-20261010/](../../../../../results/proto-native-dispatch-skew-20261010),
**2,823,587 bytes in 52 compressed files**, including used sources/commands,
objects/loader, complete KVM serial/archive, all five permutations/trial,
result values, linked code and symbol data. Derived uncompressed files retire
only after analysis/extracts are pushed; compressed evidence remains. The
canonical image stays in place. Only this native fixture uses the existing
KVM transport; its ELF carrier argument is ignored. One small run, no
whole-image batch, product or kernel edits.

```sh
python3 experiments/proto/archive/dispatch/native-dispatch-skew/run.py --out results/proto-native-dispatch-skew-NEW
python3 experiments/proto/archive/dispatch/native-dispatch-skew/extract.py --out results/proto-native-dispatch-skew-NEW --csv-dir experiments/proto/archive/dispatch/native-dispatch-skew
```

**Next:** Does moving the same dominant frequency from target 0 to target 7
change the result with these common bodies and both immediate histories?

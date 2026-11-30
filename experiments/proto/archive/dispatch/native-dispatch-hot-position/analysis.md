# Moving the dominant native target did not establish a dispatch-cost change

**Question:** Does moving the same dominant frequency from target 0 to target
7 change branch-tree versus jump-table cost under both immediate histories?
This follows [the target-frequency control](../native-dispatch-skew/analysis.md).

**Setup:** One-vCPU/4-GiB KVM, unchanged canonical Linux 7.1.8 #10 (Oct 6
build), native user-space Clang 18.1.3 O2/static x86 code. Four entries combine
default switch / `-fno-jump-tables` dispatch and inline / shared eight-step
loop bodies. Each style's eight noinline recurrences compile once; both
entries call those same functions. The two workloads use these same entries
and guest code addresses. No BPF load or verifier invocation.

Each 256-record batch sends **228 calls (89.0625%)** to the dominant target
and four to each other target. `hot7` swaps selectors 0 and 7 in `hot0`;
selectors 1–6 stay unchanged. Counts and seeds at every source position match;
each target receives four seeds equally. Five Fisher–Yates permutations/trial
apply identically to both tables, preserving matched timed seed order. Counts
are fixed at 0, 15 or 112, masked to 127. Each arithmetic update writes a
volatile field. Steps/batch 0/3,840/28,672 and shared helper calls
0/256/3,584 match across workloads (source accounting, not event counts).
Target-specific constants change results, so each workload has its own
independent single-step oracle.

For 101 trials/count, `replayed` executes the timed permutation four times
before timing it; `fresh` executes four other permutations first. All 16
variants rotate per trial, with complete table copies outside every window.
Seed: `0x72616e646f6d0301 + cohort * 101 + trial`. Fresh specifies immediate
history, not cleared predictors/caches or globally unseen input; earlier
variants may have executed the timed order. Hardware CPU cycles cover task
user/kernel execution, excluding hypervisor time; TSC ticks are separate.
One empty-call baseline/trial cancels exactly in paired comparisons. Native
units link without LTO. Host contention, frequency, affinity and scheduling
are uncontrolled.

**Attempts:** The initial host build failed before KVM: a mechanical label
replacement also changed `std::uniform_int_distribution` to the nonexistent
`std::hot0_int_distribution`. Its compiler error and six frozen sources remain
in the initial raw directory. Correcting that identifier allowed a separate
retry; no timing is attributed to the initial attempt. [attempts.csv](attempts.csv)
records both outcomes from the saved build header and guest result.

**Result:** All **4,848 timed native batches** in the retry matched sums, final
fields and unchanged inputs; `rc=0`, BPF loads zero. Common callee addresses
and linked call targets match. Default entries have 160 symbol-text bytes,
one indirect jump, two conditional branches, five pushes/four pops. Tree
entries have 221 bytes, no indirect jumps, nine conditional branches, three
pushes/three pops. Each retains eight static direct call sites. Counts include
context/loop control; text excludes table data/alignment. One table push is
alignment storage. Inline recurrences are 425 bytes each; shared recurrences
258 each plus a 168-byte helper.

Disassembly shows three dispatch conditions on either extreme target path:
all not taken for target 0, all taken for target 7. This is a path inferred
from linked code and selectors, not a hardware branch-event measurement.
Neither target has a one-test shortcut.

The paired change in dispatch cost is computed per trial as
`(tree − table)hot7 − (tree − table)hot0`, in cycles/record.
Cells are median [middle half]; positive pairs out of 101:

| Count | Warmup | Inline | Shared |
|---|---|---|---|
| 0 | Replayed | −0.484 [−1.254, +0.461]; 35 | −0.219 [−0.871, +0.809]; 40 |
| 0 | Fresh | +0.180 [−2.230, +1.820]; 55 | +0.699 [−1.961, +2.027]; 68 |
| 15 | Replayed | +0.344 [−0.656, +1.133]; 61 | +0.246 [−0.504, +1.020]; 62 |
| 15 | Fresh | +0.363 [−1.570, +2.516]; 58 | +0.598 [−1.531, +1.582]; 61 |
| 112 | Replayed | +1.164 [−0.816, +2.324]; 67 | +0.164 [−2.191, +2.535]; 51 |
| 112 | Fresh | +0.469 [−0.691, +1.805]; 62 | +0.699 [−1.742, +3.398]; 59 |

All 12 middle halves cross zero. This run did not establish a consistent
change in relative dispatch cost by that descriptive measure; it does not
prove the targets cost the same. All 24 underlying tree-minus-table middle
halves stay negative. For 112-step fresh inline execution, these comparisons
are −3.020 [−3.672, −2.301] for hot0 and −2.457 [−3.203, −1.719] for hot7.

Absolute costs can move together without establishing a relative change.
With zero steps and replayed history, hot7-minus-hot0 is +0.742 cycles/record
[+0.441, +1.453] for table/inline and +0.441 [+0.039, +0.824] for tree/inline.
The corresponding relative change is −0.484 [−1.254, +0.461], computed from
four windows per trial, not by subtracting marginal medians. Other absolute,
warmup and sharing comparisons remain in CSVs.

All **55 negative adjusted-cycle samples**, zero negative adjusted TSC samples
and every outlier remain; no filtering, perf scaling or timed-variant
multiplexing. For zero/hot0/replayed/tree/inline trial 51, 18,298 cycles minus
a 90,444-cycle baseline gives −72,146 adjusted cycles, not negative work.
Common baselines cancel algebraically; separate windows remain noisy.
Clocksource was unobserved. Quartiles are descriptive, not confidence intervals.

**What it teaches:** Different compiled branch directions are a reason to
measure, not evidence of a relative penalty by themselves. This target swap
also changes callee constants/addresses and table destinations; branch
prediction/cache causes remain unisolated. Dispatch forms retain different
entry frames, registers and layout. No universal dispatch/placement policy,
BPF JIT gap, kernel-function speed or WK gain follows. Selector swaps and
permutations are workload variations, not faithful kernel transformations;
aggregate checks do not establish every dynamic store or concurrent observation.
[Lesson](../../../../../archive/lessons/px2-native-dispatch-hot-position.md).

**Data/raw:** [samples.csv](samples.csv) (4,848 rows), [inputs.csv](config.csv)
(1,536), [permutations.csv](permutations.csv) (303), [results.csv](results.csv)
(48), [warmup.csv](warmup.csv) (24), [dispatch.csv](dispatch.csv) (24),
[sharing.csv](sharing.csv) (24), [position.csv](position.csv) (12),
[identity.csv](identity.csv) (24), [functions.csv](functions.csv) (21),
[execution.csv](execution.csv) (one), [attempts.csv](attempts.csv) (two):
**751,598 bytes** collectively below 1 MB. Timed hex pairs name source
records 0–255 in both input tables; all five orders/trial are in raw.

Initial diagnostic raw:
[results/proto-native-dispatch-hot-position-20261010/](../../../../../results/proto-native-dispatch-hot-position-20261010),
**36,635 bytes in 23 compressed files**, including failed used sources,
commands, compiler errors and partial native objects. Measured retry raw:
[results/proto-native-dispatch-hot-position-20261010-retry/](../../../../../results/proto-native-dispatch-hot-position-20261010-retry),
**2,792,559 bytes in 52 compressed files**, including corrected used sources,
commands, loader/objects, complete KVM serial/archive, result values, symbol
metadata and linked disassembly. Derived uncompressed files retire only after
analysis/extracts are pushed; compressed evidence remains. Canonical image
stays in place. Only this fixture uses the existing KVM transport; its native
ELF carrier argument is ignored. One small KVM run; no whole-image batch,
product or kernel edits.

```sh
python3 experiments/proto/archive/dispatch/native-dispatch-hot-position/run.py --out results/proto-native-dispatch-hot-position-NEW
python3 experiments/proto/archive/dispatch/native-dispatch-hot-position/extract.py --out results/proto-native-dispatch-hot-position-NEW --csv-dir experiments/proto/archive/dispatch/native-dispatch-hot-position
```

**Next:** Will a compiler branch-probability hint create a dominant-target
shortcut, and does it help on these workloads?

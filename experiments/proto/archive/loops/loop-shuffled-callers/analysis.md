# Replaying a shuffled caller trace hid substantial timing cost

**Question:** At fixed loop counts, how do shuffled complete records compare
with blocked/round-robin callers, and does immediately replaying the timed
shuffle during warmup change the answer? This follows
[the predictable-order control](../loop-caller-order/analysis.md).

**Setup:** Eight distinct bound-127 recurrences use either inline eight-step
updates or one common noinline eight-step helper, with inline 4/2/1 tails.
Every update writes a volatile field. Two BPF programs load once; matching
native C runs separately in guest user space. Only inputs/warmup order change.
These are generated-code controls, not Linux-function benchmarks.

Each batch contains the same 256 `(count, seed, selector)` records, with
four seeds and 32 records per effective caller. Counts are fixed at 0, 15 or
112; source steps/batch are 0/3,840/28,672 and shared helper calls/batch
0/256/3,584. Blocked order visits sixteen records per caller; interleaved
order cycles through callers. Two shuffled modes time the **same permutation
in each trial**: `shuffled_warm` replays it four times first;
`shuffled_fresh` warms with four other permutations. All variants restore a
complete table before every warmup and immediately before timing.

Fisher–Yates uses `std::mt19937_64`, seeded with
`0x72616e646f6d0301 + cohort * 101 + trial`, and uniform integer draws.
Five distinct permutations are generated outside timing per trial; the fifth
is timed. Complete records move together, preserving caller/seed counts.
There are 101 different timed shuffles per count. “Fresh” means different
immediate warmups: earlier variants may already have executed the timed
order, and no predictor/cache state is cleared. Neither mode establishes
hardware unpredictability. Seed ordering changes along with caller ordering.

Clang/LLVM 18.1.3 O2, native x86/BPF v3; one-vCPU/4-GiB KVM on unchanged
canonical Linux 7.1.8 #10 (Oct 6 build), stock verifier/JIT and unchanged
limits. Each count has 101 trials rotating all sixteen order/kind/placement
variants. Generation, table copies, attach/detach and four warmups remain
outside timing. Hardware CPU cycles cover the guest task's user/kernel
execution; TSC ticks remain separate. One baseline per kind/trial cancels
exactly in same-kind paired differences. An independent single-step oracle
checks every timed sum, final field and unchanged input table. Shuffled final
fields vary with the last record; the last record is not artificially fixed.

**Result:** Both stock loads returned `rc=0` (saved `errno=22` on success
is not a failure). All **4,848 timed batches** matched: 2,424 BPF / 2,424
native. Loaded JIT text remains **3,778 inline / 2,741 shared bytes**, saving
27.4%; slots 636 / 480, functions nine / ten. Processed instructions are
39,602 / 36,941 (limit 1,000,000), total states 2,410 / 2,413, peak 232 and
maximum states/instruction 37 in both. No order recompiles or reloads code.

Paired fresh-minus-replayed hardware cycles/record: median [middle half],
101 pairs per cell. These compare identical timed records with different
immediate warmup history.

| Count | BPF inline | BPF shared | Native inline | Native shared |
|---|---:|---:|---:|---:|
| 0 | +34.027 [+31.855, +36.621] | +35.609 [+32.656, +37.344] | +25.438 [+23.730, +26.738] | +20.258 [+19.094, +21.324] |
| 15 | +37.586 [+33.730, +40.656] | +39.195 [+35.582, +42.215] | +21.508 [+19.914, +23.059] | +19.961 [+18.316, +21.609] |
| 112 | +34.902 [+31.160, +38.305] | +15.129 [+11.816, +17.930] | +2.008 [−1.547, +6.145] | +0.809 [−2.066, +4.715] |

All six BPF middle halves are positive, including zero-count inputs where
no group helper executes. Zero BPF pairs are positive 101/98 times. Native
112-step middle halves cross zero. Warmup order changed observed costs;
branch prediction, cache effects and their physical causes are not isolated.

Fresh-minus-predictable median cycles/record (full ranges in [order.csv](order.csv));
all these comparisons have positive middle halves.

| Count / kind | Versus blocked: inline | shared | Versus interleaved: inline | shared |
|---|---:|---:|---:|---:|
| 0 / BPF | +37.004 | +37.250 | +34.086 | +37.488 |
| 15 / BPF | +37.789 | +37.500 | +39.277 | +39.551 |
| 112 / BPF | +35.898 | +36.324 | +37.973 | +38.324 |
| 0 / native | +24.418 | +27.246 | +25.078 | +26.371 |
| 15 / native | +17.773 | +25.324 | +22.105 | +28.398 |
| 112 / native | +23.340 | +24.211 | +28.781 | +28.273 |

BPF shared-minus-inline medians are 0.836/−3.156/−0.496/+0.898 for zero
(blocked/interleaved/replayed/fresh), and +6.633/+5.953/+4.801/+6.551 for 15.
At 112, replayed sharing costs **+24.309 [+21.035, +26.969]**, versus fresh
**+4.488 [+1.648, +8.016]**. The within-trial change in that penalty is
**−20.297 [−24.664, −12.699]**, 18/101 positive. Native zero's penalty changes
−4.977 [−6.438, −2.820]; other fresh-minus-replayed penalty middle halves
cross zero. These are paired contrasts, not differences of marginal medians.

Native entries use jump tables; BPF entries use branches. Native inline
recurrences are leaves; shared bodies preserve registers and call the helper.
These differing paths, preceding variants, register allocation, layout,
table-copy/counter glue and uncontrolled scheduling/frequency/host contention
limit attribution. All **41 negative adjusted-cycle samples**, no negative
adjusted TSC samples and all outliers remain. No filtering, perf scaling or
timed-variant multiplexing. Guest clocksource was unobserved. Quartiles are
descriptive, not confidence intervals.

**What it teaches:** A shuffled trace repeatedly used in warmup can become a
replay workload. State the immediate warmup history and test it on identical
timed records; counts/text alone do not determine cycles or sharing cost.
Reordering volatile records is a workload variation, not a faithful Linux
lowering. Aggregate checks do not prove every dynamic store, fault or
concurrent observation. No universal call price, WK gain or product policy
follows. [Lesson](../../../../../archive/lessons/px2-shuffled-caller-warmup.md).

**Data/raw:** [results.csv](results.csv) (48 rows), [sharing.csv](sharing.csv)
(24), [order.csv](order.csv) (108), [inputs.csv](config.csv) (1,536),
[admission.csv](admission.csv) (two) and [functions.csv](functions.csv) (19).
All timing samples are split into [zero](samples-zero.csv),
[15-step](samples-small.csv) and [112-step](samples-groups.csv) CSVs (1,616
rows each). Timed permutations and warmup distinctness counts are in
[zero](permutations-zero.csv), [15-step](permutations-small.csv) and
[112-step](permutations-groups.csv) CSVs (101 rows each). Each pair of hex
digits in `timed` names a source record 0–255 in blocked [inputs.csv](config.csv).
All twelve CSVs total **776,407 bytes**, collectively below 1 MB.
[Raw](../../../../../results/proto-loop-shuffled-callers-20261010): **5,592,578 bytes**
in 69 compressed files, including all five permutations per trial, result
values, used/final extraction sources, commands, IR, objects, loader, complete
KVM serial/archive, stock logs and native/JIT code. Build files remain until
analysis/extracts are pushed; compressed raw remains thereafter. Canonical
inputs stayed in place. One small KVM run; no whole-image batch/product edits.

```sh
python3 experiments/proto/archive/loops/loop-shuffled-callers/run.py --out results/proto-loop-shuffled-callers-NEW --iterations 256
python3 experiments/proto/archive/loops/loop-shuffled-callers/extract.py --out results/proto-loop-shuffled-callers-NEW --csv-dir experiments/proto/archive/loops/loop-shuffled-callers
```

**Next:** Does compiling native dispatch as a branch tree rather than a jump
table change warmup sensitivity on identical shuffled records?

# Native branch dispatch changed warmup sensitivity with common callees

**Question:** Does compiling native dispatch as a branch tree rather than a
jump table change warmup sensitivity on identical shuffled records? This
follows [the shuffled-caller control](../../loops/loop-shuffled-callers/analysis.md).

**Setup:** Four native entries: inline/shared loop bodies, each dispatched by
Clang's default switch or `-fno-jump-tables`. Each style's eight noinline
recurrences compile **once** and both dispatch entries call those exact
functions at the same guest addresses. The shared style has one common
eight-step helper. Counts are masked to 127; tails inline 4/2/1 updates;
every update writes a volatile field. Entry and body units link without LTO.
This is a native-only compiler control; no BPF program loads or verifier runs.

One-vCPU/4-GiB KVM on unchanged canonical Linux 7.1.8 #10 (Oct 6 build),
Clang 18.1.3 O2/static x86 executable, native user-space execution. Each batch
contains the same 256 complete `(count, seed, selector)` records, with four
seeds and 32 records per effective caller. Counts are fixed at 0, 15 or 112;
source steps/batch 0/3,840/28,672, shared helper calls 0/256/3,584. All eight
variants in each trial time the same permutation. `replayed` warms with it
four times; `fresh` warms with four other permutations. Every warmup/timed
window receives a fresh table copy outside timing. Fisher–Yates/mt19937_64,
seed `0x72616e646f6d0301 + cohort * 101 + trial`, matches the preceding input
setup. There are 101 distinct timed shuffles per count; all eight variants
rotate within each trial. “Fresh” specifies immediate history, not globally
unseen input or cleared predictor/cache state. Earlier variants may have
executed the timed order; seeds move along with callers.

Hardware CPU cycles cover task user/kernel execution; TSC ticks are separate.
One empty-call baseline per trial cancels exactly in all paired contrasts.
An independent single-step oracle checks sums, final fields and unchanged
inputs for every timed batch; final fields follow the actual shuffled last
record. Host-idle, affinity, frequency and scheduling remain uncontrolled.

**Result:** All **2,424 timed native batches** matched; execution `rc=0`,
BPF loads zero. Guest addresses and linked disassembly confirm common callees.
Each entry makes eight **static** direct call sites (one selected call per
record); the flag changes dispatch, entry register use and frame setup:

| Entry, either style | Code bytes | Indirect jumps | Conditional branches | Pushes / pops |
|---|---:|---:|---:|---:|
| Default jump table | 160 | 1 | 2 | 5 / 4 |
| Branch tree | 221 | 0 | 9 | 3 / 3 |

Counts include the context test and batch loop. Bytes are symbol text;
read-only jump-table data and alignment are excluded. One table push is
alignment space, restored by stack adjustment rather than a pop. Inline
recurrences are leaves; shared recurrences preserve registers and call the
helper. Their code and addresses are common to both entries within a style.

Paired fresh-minus-replayed cycles/record: median [middle half], 101 pairs
per cell. This compares identical timed records with different warmup history.

| Count | Table inline | Table shared | Tree inline | Tree shared |
|---|---:|---:|---:|---:|
| 0 | +23.730 [+21.852, +25.430] | +19.750 [+18.180, +21.035] | +28.562 [+11.695, +33.512] | +26.844 [+14.355, +31.441] |
| 15 | +23.055 [+21.191, +24.586] | +21.371 [+19.730, +22.969] | +30.332 [+11.801, +33.566] | +19.070 [+16.777, +31.430] |
| 112 | +1.062 [−0.711, +2.980] | +0.434 [−1.262, +2.129] | +24.461 [+13.730, +35.047] | +12.012 [+8.777, +15.105] |

The dispatch change in warmup cost is computed per trial as
`(fresh − replayed)tree − (fresh − replayed)table`:

| Count | Inline: median [middle half]; positive/101 | Shared: median [middle half]; positive/101 |
|---|---|---|
| 0 | +5.770 [−12.055, +11.109]; 53 | +6.801 [−5.020, +12.109]; 57 |
| 15 | +0.641 [−11.477, +11.410]; 51 | −2.188 [−5.820, +9.586]; 41 |
| 112 | +25.492 [+12.207, +35.312]; 89 | +10.535 [+3.152, +15.105]; 78 |

At 112 steps, branch-tree warmup sensitivity exceeds the table's through the
middle half in both placements. Zero/15-step change middle halves include
zero. Replayed 112-step tree-minus-table cost is −26.562 inline
[−28.375, −24.637] and −7.977 shared [−9.789, −6.164]. Fresh comparisons are
−4.688 [−12.848, +7.789] and +3.379 [+0.641, +6.062]. Thus the apparent tree
advantage in a replay workload does not carry uniformly to the other history.
All dispatch and sharing comparisons remain in the CSVs.

All **33 negative adjusted-cycle samples**, no negative adjusted TSC samples
and every outlier remain; no filtering, perf scaling or timed-variant
multiplexing. Clocksource was unobserved. Common baselines cancel algebraically;
separate windows remain noisy. Quartiles describe this run, not confidence
intervals. Entry layout, register allocation, loop induction code and preceding
variants still differ; no branch-prediction/cache mechanism is isolated.

**What it teaches:** A dispatch compilation option changes more than the
branch instruction, even with common callee code held fixed. Immediate
history can change relative native costs substantially; a replay-only timing
is insufficient to price a dispatch or choose placement. No BPF/native gap,
Linux-function speed, WK gain or product policy follows. Permuting volatile
records is a workload variation, not a faithful source transformation; final
aggregate checks do not prove every dynamic store or concurrent observation.
[Lesson](../../../../../archive/lessons/px2-native-dispatch-shape-warmup.md).

**Data/raw:** [results.csv](results.csv) (24 rows), [warmup.csv](warmup.csv)
(12), [dispatch.csv](dispatch.csv) (12), [sharing.csv](sharing.csv) (12),
[contrasts.csv](contrasts.csv) (six), [samples.csv](samples.csv) (2,424),
[functions.csv](functions.csv) (21), [inputs.csv](config.csv) (768),
[permutations.csv](permutations.csv) (303), [execution.csv](execution.csv)
(one): **439,912 bytes** total, collectively below 1 MB. Hex pairs in
`timed` name source records 0–255 in the count's input table.
[Raw](../../../../../results/proto-native-dispatch-warmup-20261010): **2,630,008 bytes**
in 52 compressed files: used sources/commands, native objects/loader,
complete KVM serial/archive, all five permutations/trial, result values,
ELF/symbol data and native disassembly. Only this fixture uses the KVM
transport; its native ELF carrier argument is ignored by the runner.
Uncompressed derived files remain until analysis/extracts are pushed;
compressed evidence remains thereafter. Canonical image stays in place.
One small KVM run; no whole-image batch, product or kernel edits.

```sh
python3 experiments/proto/archive/dispatch/native-dispatch-warmup/run.py --out results/proto-native-dispatch-warmup-NEW
python3 experiments/proto/archive/dispatch/native-dispatch-warmup/extract.py --out results/proto-native-dispatch-warmup-NEW --csv-dir experiments/proto/archive/dispatch/native-dispatch-warmup
```

**Next:** Does skewing a closed target set toward one hot caller change the
branch-tree/table comparison under the same two immediate histories?

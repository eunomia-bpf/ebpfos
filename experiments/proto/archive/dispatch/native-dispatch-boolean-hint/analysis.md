# A Boolean probability hint retained weights and shortened native dispatch

**Question:** Does a Boolean dominant-target guard retain probability weights
and produce a useful shortcut? This follows [the numeric-switch hint control](../native-dispatch-probability/analysis.md).

**Setup:** Three native entries per body style: `tree`, the original eight-case
switch; `guard`, an explicit `if (selected == 0)` call/continue before that
switch; `hint`, the same guard tested through
`__builtin_expect_with_probability(selected == 0, 1, 0.890625)`.
Clang 18.1.3 O2/static x86, all entries compiled with `-fno-jump-tables` and
linked without LTO. Each style's eight noinline recurrences compile once and
serve all entries at the same guest addresses. Bodies inline eight arithmetic
steps or call a common eight-step helper; every update writes a volatile field.
One-vCPU/4-GiB KVM on unchanged canonical Linux 7.1.8 #10 (Oct 6 build).
No BPF load, verifier invocation or jump-table comparison.

Each batch has 256 records: 228 for the dominant target and four for each
other target. `hot0` matches the hint's 89.0625% expectation; `hot7` swaps
selectors 0/7, so target 0 occurs four times. Four seeds occur equally within
every target. Counts 0/112 give steps/batch 0/28,672 and shared helper calls
0/3,584 across workloads (source accounting). Counts, seeds and permutation
indices match; target constants change values, so each workload has its own
independent single-step oracle. Zero and long bodies keep this control small.

For 101 trials/count, all 24 variants rotate per trial. Replayed history runs
the timed permutation four times; fresh runs four other permutations before
it. Complete tables restore outside every window. Same Fisher–Yates indices
apply to both workloads; seed `0x72616e646f6d0301 + cohort_index * 101 + trial`,
with indices 0/1 for counts 0/112. Fresh specifies immediate history, not
cleared hardware state or globally unseen input. Hardware cycles cover task
user/kernel execution excluding hypervisor time; TSC ticks are separate.
One empty-call baseline/trial cancels exactly in paired contrasts. Host
contention, frequency, affinity and scheduling remain uncontrolled.

**Result:** All **4,848 timed native batches** matched sums, final fields and
unchanged inputs; `rc=0`, BPF loads zero. Host IR/code diagnostics show:

| Entry, either style | Initial probability calls | Optimized branch weights | Text bytes | Dispatch conditions: target 0 / 7 |
|---|---:|---|---:|---:|
| Tree | 0 | Absent | 221 | 3 / 3 |
| Unhinted guard | 0 | Absent | 221, identical to tree before relocation | 3 / 3 |
| Hinted Boolean guard | 1 | Retained on switch | 185 | 1 / 4 |

The optimizer folds both guards into switches; the hinted switch retains
profile data. Its case-0 weight prints as `i32 -469762048`, the unsigned
32-bit pattern 3,825,205,248, not a negative probability. The other eight
weights are 58,720,256 each. All six entries have nine static conditional
branches including context/batch control, eight static direct call sites,
no indirect jumps and three pushes/pops. Symbol text includes padding.
Tree/guard unlinked text and nine relocations match exactly per style;
hinted text and relocation positions/order differ. Linked sites differ too.

Linked disassembly reaches target 0 through one **taken** branch in the
hinted entry, versus three not-taken dispatch conditions in tree/guard.
Target 7 instead passes four conditions, one taken, versus three taken.
[paths.csv](paths.csv) records manual linked-code path inspection, excluding
context/loop control; these are inferred counts, not hardware event counters.

Paired hinted-minus-unhinted-guard hardware cycles/record, median [middle
half], 101 pairs/cell. This compares the same Boolean source guard with and
without probability metadata:

| Count | Dominant target | History | Inline | Shared |
|---|---|---|---:|---:|
| 0 | 0 | Replayed | −1.273 [−1.684, −0.871] | −1.703 [−2.062, −1.168] |
| 0 | 0 | Fresh | −0.590 [−1.590, +0.238] | −1.172 [−2.430, −0.570] |
| 0 | 7 | Replayed | +0.773 [−0.668, +1.258] | +0.680 [+0.043, +1.125] |
| 0 | 7 | Fresh | +0.652 [−0.277, +1.578] | +0.355 [−0.379, +1.020] |
| 112 | 0 | Replayed | +0.703 [−1.062, +1.855] | +1.695 [+0.059, +3.316] |
| 112 | 0 | Fresh | +0.496 [−0.570, +2.918] | +1.559 [−0.086, +3.227] |
| 112 | 7 | Replayed | −1.188 [−2.555, −0.004] | −0.711 [−2.426, +1.375] |
| 112 | 7 | Fresh | −1.688 [−4.531, −0.496] | −0.898 [−3.199, +0.730] |

Zero-step shared replay changes from a gain with the expected target to a
penalty with target 7. The paired change in that hint cost is +2.090
[+1.164, +2.957], 87 positive pairs. But shorter dispatch does not ensure a
gain around long work: hot0/shared/replayed is +1.695 with its middle half
positive, while hot7/inline/fresh is −1.688 with its middle half negative.
These do not establish a general rule based on branch depth or correctness
of the probability. All comparisons against the original tree remain in CSV.

The identical-code guard control also moves: zero/hot0/inline/replayed
`guard − tree` is −1.871 [−2.414, −1.453]. Entry locations, call displacements
and preceding history differ. Thus hinted-minus-guard timing includes a real
code change and site/window effects; no per-branch price or physical
cache/prediction mechanism is isolated.

All **91 negative adjusted-cycle samples**, zero negative adjusted TSC samples
and every outlier remain, without filtering, scaling or timed-variant
multiplexing. Zero/hot0/replayed/hint/inline trial 39 measures 17,821 cycles
against a 46,503 baseline: −28,682 adjusted cycles, not negative work.
Common baselines cancel algebraically; separate windows remain noisy.
Clocksource was unobserved. Quartiles are descriptive, not confidence intervals.

**What it teaches:** The source form matters: this Boolean hint retains weights
where the previous numeric assignment lost them, while an unhinted source
shortcut is optimized back into the tree. Actual code must be inspected;
metadata alone, branch depth and text size do not determine cycles. No general
hint/dispatch policy, BPF JIT gap, Linux-function speed or WK gain follows.
Selector/permutation changes are workload variations, not authorized kernel
transformations; matching aggregates does not establish every dynamic store
or concurrent observation. [Lesson](../../../../../archive/lessons/px2-native-boolean-dispatch-hint.md).

**Data/raw:** [samples.csv](samples.csv) (4,848 rows), [inputs.csv](config.csv)
(1,024), [permutations.csv](permutations.csv) (202), [results.csv](results.csv)
(48), [warmup.csv](warmup.csv) (24), [dispatch.csv](dispatch.csv) (48),
[sharing.csv](sharing.csv) (24), [mismatch.csv](mismatch.csv) (24),
[identity.csv](identity.csv) (24), [functions.csv](functions.csv) (23),
[ir.csv](ir.csv) (six), [frontend.csv](frontend.csv) (six), [code.csv](code.csv)
(six), [paths.csv](paths.csv) (12, manual static inference),
[execution.csv](execution.csv) (one): **693,052 bytes** collectively below 1 MB.
Timed hex pairs name source records 0–255; all five orders/trial are in raw.

Raw: [results/proto-native-dispatch-boolean-hint-20261010/](../../../../../results/proto-native-dispatch-boolean-hint-20261010),
**2,351,482 bytes in 70 compressed files**, including six used sources,
commands/objects/loader, complete KVM serial/archive, all results, linked
code and initial/optimized IR. Derived uncompressed files retire only after
analysis/extracts are pushed; compressed evidence remains. Canonical image
stays in place. The existing KVM transport carries only this native fixture;
its ELF carrier argument is ignored. One small KVM run, no whole-image batch,
product or kernel edits.

```sh
python3 experiments/proto/archive/dispatch/native-dispatch-boolean-hint/run.py --out results/proto-native-dispatch-boolean-hint-NEW
python3 experiments/proto/archive/dispatch/native-dispatch-boolean-hint/extract.py --out results/proto-native-dispatch-boolean-hint-NEW --csv-dir experiments/proto/archive/dispatch/native-dispatch-boolean-hint
```

`paths.csv` is an analysis of this run's linked code; re-inspect the paths
when rebuilding with a different compiler or layout.

**Next:** Do these Boolean guards retain weights, change code and admit on
the BPF backend and unchanged verifier for the same small closed target set?

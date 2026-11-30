# BPF dispatch hints after different warmup orders

**Question:** With timed records unchanged, do four different warmup orders
change the Boolean BPF hint's benefit or target-mismatch cost from the
[preceding cycle control](../bpf-boolean-dispatch-cycles/analysis.md)?

**Setup:** The same six entries: original eight-case tree, unhinted Boolean
target-0 guard, and guard hinting probability 0.890625, each with inline or
shared eight-step recurrence bodies. Every update writes a volatile field.
Body IR compiles once per style; counts remain masked to 0–127. Timed
counts are **0 or 112**, with 256 complete records, four seeds equally
represented within each target, and 228 records selecting target 0 (`hot0`)
or target 7 (`hot7`); each other target gets four. Hot7 swaps 0/7 while
preserving each record's count and seed. This is a toy workload, not Linux
functions or a kernel-source transformation.

Clang **18.1.3**, `-O2 -g`, ordinary LLVM 18 BPF v3; entries also use
`-fno-jump-tables`. The C++ harness uses the libbpf C API and canonical
static library. One **one-CPU, 4-GiB KVM guest** boots the canonical image
in place: **Linux 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026, x86-64**.
The stock verifier/JIT and budgets are unchanged. All six programs load
once; the same JIT copies and maps serve both histories. A raw `sys_enter`
attachment runs the fixture only for `getpid`. Public program information
supplies loaded code, addresses and function lengths.

There are **101 trials per count**. Each generates five Fisher–Yates orders
of complete records using `mt19937_64`, `uniform_int_distribution` and seed
`0x72616e646f6d0501 + cohort_index*101 + trial`. Phases 0–3 are warmup orders;
phase 4 is timed. Every trial uses those orders across both distributions
and all programs. Replayed warmup uses phase 4 four times; fresh uses phases
0–3. Both perform four map copies and four warmup calls, then restore phase 4
with a fifth copy outside timing. The 24 variants rotate by trial. “Fresh”
means four different immediately preceding orders, not globally unseen data
or reset hardware state. Earlier variants and native checks may have run
phase 4. All five orders are distinct in each observed trial.

Only **BPF is timed**. Native C `guard_inline_entry`, compiled from the same
source with common inline bodies and no LTO, separately checks each timed
table outside timing. Hardware `cpu_cycles` counts user/kernel task work,
excluding hypervisor cycles; TSC ticks are separate. One unattached syscall
baseline per trial cancels exactly in all paired comparisons. Attachment,
copies, native/oracle work and output checks are outside the window; tracing,
entry and counter glue remain. Frequency, physical affinity, host work and
scheduling were uncontrolled; guest clocksource was unobserved. This is a
new guest and copy protocol, not a paired subtraction from the prior run.

**Result:** All six programs admitted; **4,848 timed BPF batches and 404
untimed native batches** matched an independent C++ single-step oracle:
sum, final observed field and unchanged inputs. These bounded checks do not
prove every intermediate store, fault, concurrency or Linux-source semantics.
No native cycles were measured.

Different warmups increased zero-step costs through their middle half in
**10 of 12** program/distribution comparisons. For the hinted hot0 entries,
fresh minus replayed is **+3.480 [+1.578, +6.238] cycles/record inline** and
**+3.570 [+0.543, +5.996] shared**. All 12 long-body history comparisons have
middle halves crossing zero. No group helper runs at zero count.

The change in the hint's cost is computed within each trial as
`(hint_fresh − guard_fresh) − (hint_replayed − guard_replayed)`, then divided
by 256. Median [25th, 75th percentile] over 101 pairs:

| Count | Dominant target | Inline change in hint cost | Shared change in hint cost |
|---|---|---:|---:|
| 0 | 0 | +0.480 [−1.863, +3.152] | +0.754 [−2.324, +4.586] |
| 0 | 7 | −0.254 [−4.816, +2.961] | +0.309 [−2.375, +3.238] |
| 112 | 0 | +0.512 [−3.270, +2.969] | −0.398 [−5.531, +3.016] |
| 112 | 7 | −0.859 [−6.043, +3.207] | −0.461 [−5.402, +4.410] |

All eight changes cross zero through their middle half. Likewise all four
changes in mismatch cost, defined as hot7-minus-hot0 hint cost, cross zero.
Zero/inline's mismatch-cost change is −2.277 [−7.531, +2.973]; zero/shared
is +0.344 [−6.707, +5.285]. This does not prove an invariant relative cost.
In this guest, zero/hot0 hint-minus-guard has negative middle halves for both
styles/histories; every zero/hot7 and every long-body hint-minus-guard middle
half crosses zero. Quartiles are descriptive, not confidence intervals.

Code/proof sizes reproduce the preceding control: inline tree/guard/hint
are **636 slots**, **3,778/3,778/3,774 JIT bytes**, with
**39,602/39,602/31,111 processed instructions**; shared are **480 slots**,
**2,741/2,741/2,737 bytes**, and **36,941/36,941/28,450 processed**. The limit
stays 1,000,000. Entry JIT text is 234/234/230 bytes. Tree/guard unlinked text
and ten relocations match; all entries have 44 slots, 42 instructions, eight
calls and nine conditional branches. Only hints retain switch weights.
Different entries own separate JIT copies; each copy stays fixed across
histories. History changes require no new compilation or verification.

All **62 negative adjusted-cycle values**, zero negative adjusted TSC values
and all outliers remain. Zero/hot0/fresh/inline/hint trial 35 has 23,807 raw
cycles against a 53,058 baseline: −29,251 adjusted cycles, not negative work.
Neither samples nor baselines report multiplexing; no filtering or scaling.
Common baselines cancel, but separate windows remain noisy.

**What it teaches:** A measurable absolute warmup cost does not by itself
establish a change in relative hint benefit or mismatch cost. Compute those
paired differences directly; subtracting summary medians is different.
This run shows no consistent relative history change and no equality proof,
general hint policy, isolated prediction mechanism, Linux speed or WK gain.
[Lesson](../../../../../archive/lessons/px2-dispatch-warmup-absolute-versus-relative.md).

**Data/raw:** **19 adjacent CSVs, 917,006 bytes collectively**:
[samples.csv](samples.csv) (4,848 raw cycles/TSC and enabled/running intervals),
[baselines.csv](baselines.csv) (202; join by cohort/trial for adjusted values),
[native-checks.csv](native-checks.csv) (404 expected fields/match flags),
[inputs.csv](config.csv) (1,024), [permutations.csv](permutations.csv) (1,010,
all warmup and timed orders), [results.csv](results.csv) (48),
[dispatch.csv](dispatch.csv) (48), [history.csv](history.csv) (24),
[hint-history.csv](hint-history.csv) (eight), [mismatch.csv](mismatch.csv)
(eight), [mismatch-history.csv](mismatch-history.csv) (four),
[admission.csv](admission.csv) (six), [functions.csv](functions.csv) (57),
[native-functions.csv](native-functions.csv) (nine ELF functions),
[ir.csv](ir.csv) (six), [frontend.csv](frontend.csv) (six),
[code.csv](code.csv) (six), [execution.csv](execution.csv) (one), and
[shape.csv](shape.csv) (six, post-run static inspection).

Raw: [results/proto-bpf-dispatch-warmup-20261010/](../../../../../results/proto-bpf-dispatch-warmup-20261010),
**5,273,029 bytes in 127 compressed files**, including seven executed sources,
compiler/IR/objects/loader, complete KVM serial/archive, all measured/final
fields, verifier logs, public JIT/native code and the separately saved
post-run inspection script. Archived uncompressed work retires only after
analysis and extracts are pushed; compressed evidence remains. No canonical
IR/BTF/image copy, product/kernel edit or whole-image batch. The existing WK
guest helper carries only this small fixture.

```sh
python3 experiments/proto/archive/dispatch/bpf-dispatch-warmup/run.py --out results/proto-bpf-dispatch-warmup-NEW
python3 experiments/proto/archive/dispatch/bpf-dispatch-warmup/extract.py --out results/proto-bpf-dispatch-warmup-NEW --csv-dir experiments/proto/archive/dispatch/bpf-dispatch-warmup
python3 experiments/proto/archive/dispatch/bpf-dispatch-warmup/inspect.py --out results/proto-bpf-dispatch-warmup-NEW --csv-dir experiments/proto/archive/dispatch/bpf-dispatch-warmup
```

**Next:** Does the BPF hint's measured benefit change with 64, 128 and 256
records per entry, when target frequencies and the chosen history are held fixed?

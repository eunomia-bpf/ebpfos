# Reversing the order of retained load groups

**Question:** Does reversing group order change each copy's argument-order cost,
with programs and their shared data map still loaded? This follows
[retained timing phases](../bpf-private-continuation-timing-phases/README.md).

**Setup:** Unchanged C fixtures: pointer-first/last five-argument private steps,
sizes 4/16, 24-byte state, returned cursor, caller index/sum reads, call ceilings
64/16. Eight groups each load four entries and empty separately from one small
ELF. All forty objects/descriptors stay alive for both sweeps. The other 39
objects reuse the first `.data` map with `bpf_map__reuse_fd`; no sweep reload.
Native code/data stay fixed. Inputs and private state reset outside each window.

Both sweeps run the cheap 255-record forward walk: recurrence zero,
target 0 in 57/64 positions plus seven other targets. Each sweep has 31 trials.
Phase 0 visits groups as `(trial + load_position) % 8`; phase 1 reverses this
rotation as `(trial + 7 - load_position) % 8`. Thus a group's timing position
moves to `7 - previous_position` in the matching trial. Each group still runs
both window orders: `(trial + position) % 8` forward, `(trial + 7 - position) % 8`
reversed, with precedence `(trial + load + order_position) % 2`. Four warmups
precede each 64-invocation window and control. Phase 0 completes before phase 1,
which restarts trial numbering. One BPF entry is attached at a time, none during
native windows. Setup, map writes, attachment and checks are outside timing.

Hardware task perf cycles include user/kernel and exclude hypervisor. Fresh
same-group/window-order/kind controls precede each schedule: empty native function,
or getpid through empty raw syscall BPF. Adjusted cost is `(window-control)/64`.
Last-minus-first cancels its common control. Group-order changes compare matching
load/trial/window-order/kind; argument changes use four actual windows.
`phase` and `group_order` are both 0 for forward groups, 1 for reversed groups;
`order` records the separate within-group window order. TSC ticks stay separate.
Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
same native C/flags; C++ libbpf C API harness. One KVM guest, one vCPU, 4 GiB,
canonical Linux 7.1.8 #10 SMP PREEMPT in place, stock verifier/JIT/budgets.

**Result:** [Paired cycles](paired-cycles.csv), BPF last-minus-first median
cycles per 255-record invocation. Each cell is **forward / reversed window order**;
group order is the column:

| Group | Size 4 forward groups | Size 4 reversed groups | Size 16 forward groups | Size 16 reversed groups |
|---:|---:|---:|---:|---:|
| 0 | +94.4/+107.2 | +122.6/+116.0 | −652.2/−631.8 | −539.7/−548.0 |
| 1 | −270.2/−277.1 | −269.9/−264.3 | −295.5/−287.0 | −290.9/−297.4 |
| 2 | −222.9/−231.3 | −221.5/−232.8 | +115.5/+118.0 | +113.5/+114.8 |
| 3 | +9.2/+16.7 | +10.5/+0.7 | −420.7/−439.9 | −424.7/−423.1 |
| 4 | +324.2/+329.0 | +317.6/+323.4 | +160.6/+159.2 | +159.4/+161.2 |
| 5 | −1.5/−2.4 | −7.1/−1.9 | +299.3/+291.2 | +301.6/+303.2 |
| 6 | −376.5/−369.7 | −348.9/−364.0 | +41.8/+49.7 | +41.1/+46.9 |
| 7 | −116.2/−112.7 | −114.9/−115.8 | +256.7/+269.7 | +270.2/+271.4 |

All 32 BPF median signs persist between group orders and agree across window
orders. Eight of 64 BPF middle halves contain zero: size 4 groups 3/5 in both
sweeps and window orders. The other middle halves are 28 positive and 28 negative.
[Group-order contrast changes](paired-group-order-change.csv): 31/32 BPF middle
halves contain zero, medians −20.5 to +83.1. The exception is group 6 forward
windows, size 4, +35.9 [8.6, 75.0], without a sign flip. All 64 BPF
[per-form group-order changes](group-order-cycles.csv) contain zero, medians
−91.8 to +25.2. Quartiles describe these samples, not confidence intervals or
proof of no effect; the small size-4 contrasts do not select an order.

Native median signs also persist in all 32 comparisons. All 32 native contrast
change middle halves contain zero, medians −187.4 to +157.1; 62/64 per-form
changes contain zero. Exceptions are first4, group 1 forward windows,
+32.1 [1.5, 45.1], and group 4 reversed windows, +35.2 [12.0, 63.0].
Native group labels are timing slots for the same code/data. Relative to group 0,
[load contrast changes](paired-load-change.csv) exclude zero in 56/56 BPF and
0/56 native middle halves. All [window-order contrast changes](paired-order-change.csv)
contain zero. [Full timings](timings.csv)/[native gaps](native-gap.csv) retain both
sweeps; all 128 gap middle halves are positive, median gaps +4,413.1 to +5,449.4
cycles include different entry paths rather than a whole-kernel ratio.

[Admission](admission.csv): all forty loads admit; paired processed work at sizes
4/16 stays 62,540/112,798, total states 3,202/4,675, peak states 264/374, limit
1,000,000. Real programs have 712 slots, JIT bytes 4,119 first / 4,120 last;
empty has two slots and 24 bytes. [Maps](maps.csv): all forty object maps have
ID 3, 4-byte key, 6,448-byte value; 32 real programs reference this single map,
eight empty programs none. [Functions](functions.csv) records 360 addresses and
initial byte comparisons: non-reference groups have 224 recurrence functions,
seven empties and three steps byte-identical to group 0; 81 other real functions
differ. Real entry/step/record addresses differ across groups, with no reload.
[Frames](stack.csv), [signatures](signatures.csv)/[BTF](btf-functions.csv),
[object comparison](code-comparison.csv) and [native code](native-code.csv) retain
24-byte entry/step frames, five physical static step arguments, paired-equal
record instructions and fixed native addresses.

[Checks](checks.csv)/[execution](execution.csv): 8,192 native and 8,192 BPF
single-invocation final checks match over counts 0–255. [Timing execution](timing-execution.csv):
all 7,936 timed final snapshots match (3,968 per kind), after 507,904 invocations;
intermediate repetitions are not individually observed. All [samples](samples.csv)
and [1,984 controls](baselines.csv) remain, with no filtering or multiplexing.
No adjusted perf cycles are negative. One adjusted TSC result is −540.7 ticks
per invocation: reversed groups, group 7, trial 20, forward windows, first16 BPF.
The actual window is 340,934 ticks / 530,344 cycles, its empty control
375,540 ticks / 88,367 cycles; adjusted perf cost remains +6,905.9 cycles.
Separate control subtraction need not yield positive elapsed ticks, and these
counter intervals do not identify the cause. Ticks are not converted or clamped.
Constant workload/repetition/matched fields are verified from raw and recorded
once in timing-execution.csv. Control medians per repetition for forward/reversed
groups are BPF 499.9/500.8, native 251.1/250.6 cycles. CPU reports AMD EPYC 7R12;
clocksource read is empty and its identity unobserved.

**What it teaches:** Moving each group to the opposite timing position retains
all point rankings here, including the small ambiguous ones; copies still
favor different argument orders. Reversal has not removed instance variation
or selected a compiler-wide order. Fixed sweep precedence mixes reversal,
elapsed time, warming, predecessors and host scheduling; it does not isolate
a causal reversal cost or establish universal stability. Native rankings differ
from the preceding guest, so they cannot be attributed solely to reversal.
Entry/filter, map/state and timer costs remain. Final snapshots establish no
Linux volatile-history, fault, concurrency, lock/IRQ/RCU, independent pointer-authority
proof or WK gain. Next question: does alternating forward/reversed group orders
within each trial remove the sweep-precedence ambiguity?

**Raw:** `results/proto-bpf-private-continuation-group-order-20261010/`.
This analysis and 26 adjacent CSVs (878,765 bytes) cover one successful scoped
KVM run and host build/code diagnostics.
Compressed sources, logs, timing windows and code remain. Archived scratch
duplicates retire only after analysis and adjacent CSVs are pushed; compressed
raw remains. No whole-image batch, product/kernel edits or canonical copies.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-group-order/run.py --out results/proto-bpf-private-continuation-group-order-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-group-order/extract.py --out results/proto-bpf-private-continuation-group-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-group-order
python3 experiments/proto/archive/loops/bpf-private-continuation-group-order/compare-code.py --out results/proto-bpf-private-continuation-group-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-group-order
python3 experiments/proto/archive/loops/bpf-private-continuation-group-order/timings.py --out results/proto-bpf-private-continuation-group-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-group-order
```

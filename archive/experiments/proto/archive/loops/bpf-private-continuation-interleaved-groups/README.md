# Both group orders within each timing trial

**Question:** Does alternating which group order runs first retain each copy's
argument-order cost, with programs and shared map loaded throughout? This follows
[separate forward/reversed sweeps](../bpf-private-continuation-group-order/README.md).

**Setup:** Unchanged C fixtures: pointer-first/last five-argument private steps,
sizes 4/16, 24-byte state, returned cursor, caller index/sum reads, ceilings 64/16.
Eight groups each load four entries and empty from one small ELF. All forty
objects/descriptors remain loaded; the other 39 objects reuse the first `.data`
map with `bpf_map__reuse_fd`. Native code/data stay fixed; inputs/state reset
outside windows. Cheap 255-record forward walk, recurrence zero, target 0 in
57/64 positions plus seven other targets.

Each of 31 trials runs both group orders. `group_order_position` 0/1 records
which sweep occurs first/second; `group_order=(trial+group_order_position)%2`
selects forward 0 / reversed 1. Groups visit `(trial+load_position)%8` forward,
`(trial+7-load_position)%8` reversed. Thus forward runs first in 16 trials,
reversed in 15. Each group keeps both window orders: `(trial+position)%8` forward,
`(trial+7-position)%8` reversed, with precedence `(trial+load+order_position)%2`.
Four warmups precede every 64-invocation window/control. One BPF entry is attached
at a time, none during native windows; setup, map writes, attachment and final
checks are outside measurement.

Hardware task perf cycles include user/kernel and exclude hypervisor. Fresh
same-group/group-order/window-order/kind controls precede each schedule: empty
native function or getpid through empty raw syscall BPF. Adjusted cost is
`(window-control)/64`; last-minus-first cancels its common control. Group-order
contrast changes use four actual windows from the same trial. Separate TSC ticks
are retained without conversion. Quartiles are descriptive: sorted indices 7/23
for 31 trials; precedence subsets use indices `n//4` and `3*n//4`, median averaging
the central pair when n=16. No outlier filtering.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
same native C/flags; C++ libbpf C API harness. One KVM guest, one vCPU, 4 GiB,
canonical Linux 7.1.8 #10 SMP PREEMPT in place, stock verifier/JIT/budgets.

**Result:** [Paired cycles](paired-cycles.csv), BPF last-minus-first median
cycles per 255-record invocation. Cells are **forward / reversed window order**:

| Group | Size 4 forward groups | Size 4 reversed groups | Size 16 forward groups | Size 16 reversed groups |
|---:|---:|---:|---:|---:|
| 0 | −117.9/−108.6 | −104.3/−99.0 | −541.4/−546.8 | −542.5/−542.7 |
| 1 | −517.4/−508.8 | −504.9/−502.7 | +665.2/+666.9 | +678.4/+655.1 |
| 2 | +470.5/+476.5 | +452.1/+468.2 | +196.4/+190.5 | +207.0/+181.9 |
| 3 | +244.8/+255.7 | +240.9/+257.1 | −327.1/−364.5 | −367.5/−371.3 |
| 4 | +258.6/+257.6 | +259.6/+268.0 | −433.5/−427.1 | −431.2/−435.2 |
| 5 | −244.6/−219.7 | −232.1/−236.7 | +41.3/+44.4 | +32.7/+48.4 |
| 6 | +367.8/+347.5 | +350.5/+355.7 | −288.0/−289.1 | −277.4/−299.8 |
| 7 | −47.5/−54.7 | −46.8/−54.0 | +224.7/+227.4 | +249.4/+229.7 |

All 32 BPF median signs persist across group orders and agree across window
orders. Six of 64 BPF middle halves contain zero, with 29 positive and 29
negative; these samples do not select a winner in every case. All 32
[group-order contrast changes](paired-group-order-change.csv) contain zero,
median changes −30.5 to +30.8 cycles. Of 64 [per-form changes](group-order-cycles.csv),
63 contain zero; group 7 forward windows first16 is −36.8 [−555.0, −22.4].

[Precedence subsets](precedence-cycles.csv) retain the 16 forward-first and 15
reversed-first trials separately. Their group-order contrast-change middle
halves contain zero in 62/64 BPF and 59/64 native rows. Both BPF exceptions
are forward-first/forward-window trials: group 0 size 4, +38.2 [9.2, 403.7],
and group 2 size 16, +46.3 [5.4, 274.2]. Combined middle halves containing zero
do not establish that each temporal subset does so. These are small descriptive
subsets, not confidence intervals or proof of a precedence effect.

Native signs also persist in all 32 comparisons. Native group-order contrast
changes contain zero in 31/32 rows; group 3 forward windows size 4 is
+66.9 [7.2, 213.0]. All native per-form changes contain zero. Relative to group 0,
[load contrast changes](paired-load-change.csv) exclude zero in 40/56 BPF and
1/56 native middle halves. All [window-order contrast changes](paired-order-change.csv)
contain zero. [Full timings](timings.csv)/[native gaps](native-gap.csv) remain;
all 128 gap middle halves are positive, medians +4,221.2 to +5,297.5 cycles,
including different entry paths.

[Admission](admission.csv): all forty loads admit; sizes 4/16 paired work stays
62,540/112,798 processed, 3,202/4,675 total states, 264/374 peak states, limit
1,000,000. Real programs have 712 slots, JIT bytes 4,119 first / 4,120 last;
empty has two slots and 24 bytes. [Maps](maps.csv): all forty object maps have
ID 3; 32 real programs reference this one 6,448-byte map, eight empties none.
[Functions](functions.csv) retains 360 addresses/initial bytes comparisons:
non-reference groups have 224 recurrence functions, seven empties and two entries
equal to group 0; 82 other real functions differ. [Frames](stack.csv),
[signatures](signatures.csv)/[BTF](btf-functions.csv), [object comparison](code-comparison.csv)
and [native code](native-code.csv) retain 24-byte entry/step frames, five physical
static step arguments and fixed native addresses.

[Checks](checks.csv)/[execution](execution.csv): 8,192 native and 8,192 BPF
single-invocation final checks match over counts 0–255. [Timing execution](timing-execution.csv):
all 7,936 timed final snapshots match (3,968 per kind), after 507,904 invocations;
intermediate repetitions are not individually observed. All [samples](samples.csv)
and [1,984 controls](baselines.csv) remain, with no multiplexing or negative
adjusted cycles/ticks. Constant workload/repetition/matched fields are verified
from raw and recorded once in timing-execution.csv. Control medians per repetition
for forward/reversed groups are BPF 496.6/494.7, native 249.1/249.1 cycles.
CPU reports AMD EPYC 7R12; clocksource read is empty and its identity unobserved.

**What it teaches:** Alternation removes always-forward-first precedence but
leaves copy disagreement and differences between temporal subsets. Trial parity
also controls rotations/window precedence; warming, predecessor history and host
scheduling remain. Changed native signs versus the preceding guest cannot be
assigned solely to scheduling: placement and harness flow changed too. No general
compiler argument order is selected. Entry/filter, map/state and timer costs
remain. Final snapshots establish no Linux volatile-history, fault, concurrency,
lock/IRQ/RCU, pointer-authority proof or WK gain. Next question: with this schedule
and retained programs, does increasing recurrence work from zero to 112 change
which argument order wins?

**Raw:** `results/proto-bpf-private-continuation-interleaved-groups-20261010/`.
This analysis and 27 adjacent CSVs (896,639 bytes) cover one successful scoped
KVM run and host build/code diagnostics.
Compressed sources, logs, timing windows and code remain. Archived scratch
duplicates retire only after analysis/CSVs are pushed; compressed raw remains.
No whole-image batch, product/kernel change or canonical IR/BTF/image copy.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/run.py --out results/proto-bpf-private-continuation-interleaved-groups-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/extract.py --out results/proto-bpf-private-continuation-interleaved-groups-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups
python3 experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/compare-code.py --out results/proto-bpf-private-continuation-interleaved-groups-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups
python3 experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/timings.py --out results/proto-bpf-private-continuation-interleaved-groups-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups
```

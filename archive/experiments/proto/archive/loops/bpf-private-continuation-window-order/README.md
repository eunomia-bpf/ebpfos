# Timing-window order with unchanged loaded steps

**Question:** Does reversing the measured window order preserve the argument-order
cycle differences? This follows [argument cycles](../bpf-private-continuation-argument-cycles/README.md).

**Setup:** Six C forms pair pointer-first and pointer-last five-argument steps
at sizes 1/4/16, with the preceding private 24-byte state, returned cursor,
caller index/sum reads and call ceilings 255/64/16 unchanged. Eight workloads
combine recurrence counts 0/112, target distributions dominated by 0/7 and
forward/random commands at 255 records. Native builds use the same C source.
The harness loads each BPF program once and keeps it loaded throughout timing;
window orders share the same native code and each form's actual JIT code/address.

Each of 31 trials measures all twelve native/BPF forms in both orders. Order 0
uses `(trial + position) % 12`; order 1 reverses that entire sequence, using
`(trial + 11 - position) % 12`. Which order runs first alternates with trial
number (16 forward-first, 15 reverse-first trials per workload). Each window
replays four warmups and 64 timed invocations. Each order gets fresh BPF/native
controls before its windows. Setup, map updates, attachment and final snapshot
checks occur outside the timed interval; input data is unchanged across orders.

The native control calls a noinline empty function; BPF controls run `getpid`
through an attached empty raw syscall BPF program. A task hardware `cpu_cycles`
perf event includes user/kernel, excludes hypervisor, and records enabled/running
durations. Separate serialized TSC ticks are retained without conversion.
Adjusted cycles are `(window - same-order same-kind control)/64`, per complete
255-record invocation. Same-kind controls cancel in each order's last-minus-first
contrast; comparing those contrasts across orders uses four actual windows
within the trial. Native gaps subtract each kind's own control. Entry/filter,
map, private state, dispatcher, recurrence and measurement costs remain inside
these costs; they do not isolate a register, spill or call-instruction price.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; C++ harness uses libbpf's C API. One KVM guest with one
vCPU and 4 GiB boots canonical Linux 7.1.8 #10 SMP PREEMPT in place.
`/proc/cpuinfo` reports AMD EPYC 7R12. The clocksource read is empty, so its
identity remains unobserved. No product/kernel edits,
verifier-budget changes, whole-image batch, or canonical IR/BTF/image copies.

**Result:** [Paired cycles](paired-cycles.csv), cheap hot-0 forward walk,
last-minus-first cycles per 255-record invocation (median [middle half]):

| Execution | Step | Forward windows | Reversed windows |
|---|---:|---:|---:|
| BPF | 1 | +9.4 [−57.3, +139.6] | −104.1 [−250.1, +31.8] |
| BPF | 4 | +766.3 [+703.2, +973.7] | +729.1 [+519.6, +807.0] |
| BPF | 16 | −368.0 [−571.2, −258.6] | −348.0 [−533.5, −283.9] |
| Native | 1 | +12.2 [−12.1, +96.3] | +20.2 [−23.1, +189.8] |
| Native | 4 | −12.3 [−72.1, +106.9] | +12.5 [−96.4, +111.1] |
| Native | 16 | −519.3 [−669.0, −325.6] | −596.1 [−792.2, −507.4] |

[Change in argument contrast](paired-order-change.csv) compares the actual
four windows within each trial. BPF selected medians are −132.8/−18.2/+154.0
at sizes 1/4/16, middle halves −470.5 to +25.8 / −442.9 to +160.6 /
−347.7 to +353.2. Across all eight workloads, all 24 BPF and 23/24 native
contrast changes have middle halves containing zero. The native exception
is the heavy hot-7 random size-16 case: +493.4 [+287.8, +2,378.6]. These are
sample quartiles, not confidence intervals or proof of no order effect.
[Per-form order costs](order-cycles.csv): all 48 BPF and 43/48 native middle
halves contain zero. Argument-contrast median signs change between schedules
in 2/24 BPF and 4/24 native cases; only eight BPF cases have both schedules'
middle halves wholly on the same side of zero. [Full timings](timings.csv)
and [native gaps](native-gap.csv) retain all eight workloads: cheap BPF-minus-native
median gaps span +4,472.2 to +7,622.8 cycles with all 48 middle halves positive;
heavy medians span −1,321.7 to +2,664.0, with 18/48 middle halves containing zero.
They include different entry paths and are not whole-kernel performance ratios.

Compared with the [preceding guest](../bpf-private-continuation-argument-cycles/README.md),
the selected BPF size-4 and size-16 differences have opposite signs in both
schedules. Twelve adjacent admission/code/check tables reproduce exactly, but
some actual JIT addresses, the harness and timing history differ between runs.
Reversing windows inside this guest does not isolate the cause of that change.

[Execution](execution.csv)/[checks](checks.csv): all 24,576 native and 24,576 BPF
single-invocation final checks match over counts 0–255, both recurrence counts,
both distributions and all four command patterns. [Timing execution](timing-execution.csv):
all 5,952 timed final snapshots match (2,976 per kind), after 380,928 timed
invocations; intermediate repetitions are not individually observed. There are
992 control windows and no multiplexed windows or negative adjusted cycles/ticks.
[Samples](samples.csv) and [baselines](baselines.csv) retain all windows/outliers.
Median control costs are 496.7 BPF / 247.3 native cycles per repetition.

[Admission](admission.csv): six real forms plus empty admit. Pair processed work
is 123,852/62,540/112,798, total states 2,766/3,202/4,675 and peak states
246/264/374, limit 1,000,000. Empty uses two instructions and 24 JIT bytes.
[Loaded functions](functions.csv), [frames](stack.csv), [object comparison](code-comparison.csv),
[signatures](signatures.csv)/[BTF](btf-functions.csv) and [native sizes](native-code.csv)
retain 692/712 loaded slots, pair JIT bytes 4,049/4,049 or 4,119/4,120,
entry frame 24 and step 8/24, five physical step arguments and static linkage.
Each real program has 11 loaded functions; no forty-visit form is attempted.

**What it teaches:** In this guest, reversal preserves the selected size-4/16
BPF signs, but the preceding guest does not reproduce them. Neither schedule
selects a general argument order. Host scheduling, warmup history and changing
predecessor windows remain uncontrolled; within-run shared code
removes reload/address changes between the two schedules, not those effects.
Final snapshots do not prove Linux read/write history, faults, concurrency,
lock/IRQ/RCU safety, independent pointer authority, a compiler rule or WK gain.
Next question: do repeated loads of the same small object change these costs
when measured using the same two schedules?

**Raw:** `results/proto-bpf-private-continuation-window-order-20261010/`.
This analysis and 21 adjacent CSVs (623,178 bytes total) cover one successful
KVM run and host build/code diagnostics. Compressed source snapshots, stock
logs, CPU information, all timing windows,
BPF/native/JIT code and archived scratch cover this one scoped run. Archived
duplicate scratch is retired only after this analysis and CSVs are pushed;
compressed raw is retained.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-window-order/run.py --out results/proto-bpf-private-continuation-window-order-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-window-order/extract.py --out results/proto-bpf-private-continuation-window-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-window-order
python3 experiments/proto/archive/loops/bpf-private-continuation-window-order/compare-code.py --out results/proto-bpf-private-continuation-window-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-window-order
python3 experiments/proto/archive/loops/bpf-private-continuation-window-order/timings.py --out results/proto-bpf-private-continuation-window-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-window-order
```

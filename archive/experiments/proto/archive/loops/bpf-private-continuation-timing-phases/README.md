# Two timing phases with retained programs

**Question:** Does each loaded copy preserve its argument-order ranking through
another timing phase, with the same programs and shared data map? This follows
[shared-map loads](../bpf-private-continuation-shared-map-loads/README.md).

**Setup:** Unchanged C fixtures: pointer-first/last five-argument private steps,
sizes 4/16, 24-byte state, returned cursor, caller index/sum reads, call ceilings
64/16. Eight groups each load four entries and empty separately from one small
ELF. All forty objects/descriptors stay alive across both phases; the other
39 objects reuse the first `.data` map with `bpf_map__reuse_fd`. No phase reload.
Native code/data remain fixed. Each window resets state outside measurement.

Both phases run the same cheap 255-record forward walk: recurrence zero,
target 0 in 57/64 positions plus seven other targets. Each phase has 31 trials,
groups rotating as `(trial + load_position) % 8`. Forward windows use
`(trial + position) % 8`, reversed windows `(trial + 7 - position) % 8`;
precedence alternates as `(trial + load + order_position) % 2`. Four warmups
precede each 64-invocation window and control. Phase 0 completes before phase 1,
which restarts trial numbering and rotations. One BPF entry is attached at a
time, none during native windows. Setup, map writes, attachment and checks
are outside timing.

Task hardware perf cycles include user/kernel and exclude hypervisor. Fresh
same-group/order/kind controls precede each schedule: empty native function,
or getpid through empty raw syscall BPF. Adjusted cost is `(window-control)/64`.
Last-minus-first cancels its common control. Phase contrasts compare matching
load/trial/order/kind, using four actual windows. TSC ticks stay separate.
Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
same native C/flags; C++ libbpf C API harness. One KVM guest, one vCPU, 4 GiB,
canonical Linux 7.1.8 #10 SMP PREEMPT in place, stock verifier/JIT/budgets.
CPU reports AMD EPYC 7R12; clocksource read is empty and its identity unobserved.

**Result:** [Paired cycles](paired-cycles.csv), BPF last-minus-first median
cycles per invocation. Each cell is **forward / reversed**:

| Group | Size 4 phase 0 | Size 4 phase 1 | Size 16 phase 0 | Size 16 phase 1 |
|---:|---:|---:|---:|---:|
| 0 | +51.7/+9.5 | +38.4/+33.8 | +58.9/+50.2 | +59.1/+57.2 |
| 1 | +585.7/+556.4 | +541.9/+570.7 | +240.0/+244.0 | +240.0/+243.3 |
| 2 | +353.4/+361.8 | +344.0/+355.8 | −181.2/−179.5 | −187.7/−173.0 |
| 3 | +245.8/+244.9 | +244.6/+240.8 | −59.4/−65.8 | −52.3/−51.4 |
| 4 | +291.9/+282.2 | +283.7/+280.0 | +24.9/+22.3 | +5.6/+12.2 |
| 5 | −268.3/−263.6 | −266.1/−250.3 | −36.5/−41.7 | −38.2/−30.8 |
| 6 | −362.4/−362.9 | −355.6/−352.8 | −415.2/−410.4 | −405.8/−410.4 |
| 7 | −889.2/−874.2 | −884.3/−858.4 | −241.7/−224.0 | −244.1/−230.2 |

All 32 BPF median signs persist between phases and agree across window orders.
Three of 64 BPF contrast middle halves contain zero: phase 0 group 0 reversed
size 4, phase 1 group 4 size 16 both orders; 29 are positive, 32 negative.
[Contrast phase changes](paired-phase-change.csv): 31/32 BPF middle halves
contain zero, medians −48.3 to +29.9. The exception is group 7 reversed size 4,
+20.7 [6.8, 40.5], without a sign flip. All 64 BPF
[per-form phase changes](phase-cycles.csv) contain zero, medians −17.5 to +23.4.

Native argument medians flip in 7/32 comparisons; 29/32 contrast changes and
62/64 per-form phase changes contain zero. Contrast-change exceptions: group 0
forward size 4, −281.6 [−787.6, −57.8]; group 4 reversed size 16,
+393.3 [20.4, 773.0]; group 5 reversed size 16, +296.9 [12.7, 650.6].
Quartiles describe samples, not confidence intervals or proof of no effect.
[Group contrast changes](paired-load-change.csv) exclude zero in 50/56 BPF
and 0/56 native middle halves. [Order contrast changes](paired-order-change.csv)
contain zero in 31/32 BPF and 26/32 native middle halves. [Full timings](timings.csv)
and [native gaps](native-gap.csv) retain both phases; all 128 gap middle halves
are positive, median gaps +4,124.3 to +5,399.0 cycles, including different entry paths.

[Admission](admission.csv): all forty loads admit; sizes 4/16 paired work remains
62,540/112,798 processed, 3,202/4,675 total states, 264/374 peak states, limit
1,000,000. Real programs have 712 slots, JIT bytes 4,119 first / 4,120 last;
empty has two slots and 24 bytes. [Maps](maps.csv): all forty object maps have
ID 3, 4-byte key, 6,448-byte value; 32 real programs reference this map, empty
programs none. [Functions](functions.csv) records 360 addresses/initial byte
comparisons: non-reference groups have 224 recurrence functions, seven empties,
one entry and two steps byte-identical to group 0, with 81 other real functions
differing. [Frames](stack.csv), [signatures](signatures.csv)/[BTF](btf-functions.csv)
and [native code](native-code.csv) retain 24-byte entry/step frames, five physical
static step arguments and fixed native addresses.

[Checks](checks.csv)/[execution](execution.csv): 8,192 native and 8,192 BPF
single-invocation final checks match over counts 0–255. [Timing execution](timing-execution.csv):
all 7,936 timed final snapshots match (3,968 per kind), after 507,904 invocations;
intermediate repetitions are not individually observed. All [samples](samples.csv)
and [1,984 controls](baselines.csv) remain, without filtering, multiplexing or
negative adjusted cycles/ticks. Constant workload/repetition/matched fields are
verified from raw and recorded once in timing-execution.csv. Control medians
in phases 0/1 are BPF 499.3/496.9, native 246.4/247.4 cycles per repetition.

**What it teaches:** This guest preserves BPF median rankings across another
sweep, while copies still disagree on argument order. Fixed native code/data
vary with timing slots. Repeated phases complement repeated loads; neither
selects a compiler argument order or establishes code placement as the sole
cause. Fixed phase precedence mixes warming, elapsed time, predecessor windows
and host scheduling. Entry/filter, map/state and timer costs remain. Final
snapshots establish no Linux volatile history, fault, concurrency, lock/IRQ/RCU,
independent pointer-authority proof or WK gain. Next question: does reversing
the order of loaded groups change within-copy argument cost with retained programs/map?

**Raw:** `results/proto-bpf-private-continuation-timing-phases-20261010/`.
This analysis and 26 adjacent CSVs (857,987 bytes) cover one successful KVM run
and host build/code diagnostics. Compressed source snapshots, stock logs, CPU
info, timing windows and native/BPF/JIT code remain. Archived scratch duplicates
retire only after analysis/CSVs are pushed; compressed raw remains. No whole-image
batch, product/kernel change or canonical IR/BTF/image copy.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-timing-phases/run.py --out results/proto-bpf-private-continuation-timing-phases-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-timing-phases/extract.py --out results/proto-bpf-private-continuation-timing-phases-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-timing-phases
python3 experiments/proto/archive/loops/bpf-private-continuation-timing-phases/compare-code.py --out results/proto-bpf-private-continuation-timing-phases-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-timing-phases
python3 experiments/proto/archive/loops/bpf-private-continuation-timing-phases/timings.py --out results/proto-bpf-private-continuation-timing-phases-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-timing-phases
```

# Repeated loads of private steps

**Question:** Do repeated loads of the same object change argument-order cycle
costs under the same two timing schedules? This follows
[window order](../bpf-private-continuation-window-order/README.md).

**Setup:** Four unchanged C forms pair pointer-first/last five-argument steps
at sizes 4/16, with private 24-byte state, returned cursor, caller index/sum
reads and call ceilings 64/16. One small ELF contains these entries, eight global
recurrences and empty. Eight groups load all five entries separately from this
ELF: 40 stock loads, each with one entry enabled and its own map. All stay loaded
during timing. Native functions and their single data object remain fixed.

One workload: cheap 255-record forward walk, target 0 dominant in 57/64 positions
plus seven other targets, recurrence count zero. Thirty-one trials rotate groups
with `(trial + load_position) % 8`. Within each group, order 0 measures eight
native/BPF form windows using `(trial + position) % 8`; order 1 reverses them
using `(trial + 7 - position) % 8`. Schedule precedence alternates using
`(trial + load + order_position) % 2`. Each window replays four warmups and 64
timed invocations. Fresh controls precede each group's schedule. Setup, map
updates, attachment and final checks are outside timing. Native windows have
no BPF attachment.

Hardware perf cycles include task user/kernel and exclude hypervisor, with
enabled/running durations recorded. Native controls call an empty noinline
function; BPF controls run getpid through an attached empty raw syscall program.
Adjusted cost is `(window - same-load same-order same-kind control)/64`, per
255-record invocation. Last-minus-first contrasts and changes between loads
use actual windows within trial; same-kind controls cancel. Per-form load
comparisons subtract each load's own control. TSC ticks remain separate.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`, same native C/flags; C++ libbpf harness. One KVM guest with one vCPU
and 4 GiB boots canonical Linux 7.1.8 #10 SMP PREEMPT in place, with stock
verifier/JIT/budgets. CPU reports AMD EPYC 7R12; clocksource read is empty and
its identity unobserved. No product/kernel edit or whole-image batch.

**Result:** [Paired cycles](paired-cycles.csv), BPF last-minus-first median
cycles per 255-record invocation:

| Group | Size 4 forward | Size 4 reversed | Size 16 forward | Size 16 reversed |
|---:|---:|---:|---:|---:|
| 0 | +255.7 | +245.1 | −34.4 | −26.2 |
| 1 | +73.9 | +65.7 | +120.1 | +107.4 |
| 2 | −335.8 | −332.5 | +472.5 | +459.5 |
| 3 | +447.7 | +430.4 | −195.7 | −183.0 |
| 4 | −308.4 | −294.8 | −581.8 | −584.9 |
| 5 | +447.5 | +450.9 | −425.3 | −412.3 |
| 6 | +156.5 | +150.4 | −20.5 | −10.2 |
| 7 | +312.6 | +310.1 | −378.1 | −364.3 |

All sixteen size-4 BPF middle halves exclude zero (12 positive, 4 negative).
Size 16 has two positive, eight negative and six containing zero. Reversal
preserves median signs for both sizes in all eight groups. Relative to group 0,
[changes in argument contrast](paired-load-change.csv) exclude zero in 24/28
BPF middle halves (median range −585.7 to +500.5), versus zero of 28 native.
[Per-form load costs](load-cycles.csv) exclude zero in 49/56 BPF middle halves
(medians −502.9 to +600.3), versus zero of 56 native. All [per-form order](order-cycles.csv)
and [argument-order changes](paired-order-change.csv) contain zero in both kinds.
Quartiles are descriptive, not confidence intervals or proof of zero effect.
[Full timings](timings.csv)/[native gaps](native-gap.csv) retain every group/order;
all 64 gap middle halves are positive, medians +4,140.2 to +5,451.8 cycles,
including different entry paths rather than measuring a whole-kernel ratio.

[Admission](admission.csv): all forty loads admit. Pair processed work remains
62,540/112,798, total states 3,202/4,675, peak states 264/374, limit 1,000,000.
Real programs have 712 slots, JIT bytes 4,119 first / 4,120 last; empty 2/24.
[Functions](functions.csv) records actual addresses and byte equality for 360
loaded functions. Each real entry/step/record has eight distinct addresses.
All 308 non-reference real function byte strings differ from load 0; seven
non-reference empties are byte-identical. [Object code](code-comparison.csv),
[frames](stack.csv), [signatures](signatures.csv)/[BTF](btf-functions.csv) and
[native code](native-code.csv) retain entry/step frames 24, five actual static
step arguments, eleven real loaded functions and fixed native addresses.

[Checks](checks.csv)/[execution](execution.csv): 8,192 native and 8,192 BPF final
single-invocation checks match over counts 0–255 for this one workload.
[Timing execution](timing-execution.csv): all 3,968 timed final snapshots match
(1,984 per kind), after 253,952 invocations; intermediate repetitions are not
individually observed. All [samples](samples.csv)/[992 controls](baselines.csv)
and outliers remain, with no multiplexed windows or negative adjusted cycles/ticks.
Median controls are 505.7 BPF / 247.9 native cycles per repetition.

**What it teaches:** Equal ELF, verifier counters and JIT sizes do not select
an argument-order winner. Ranking varies between loaded copies in one guest.
JIT and map placement change together; warming, predecessors, load timing and
host scheduling remain confounders. Fixed native windows expose temporal effects.
Residual entry/filter, map, state and timer work prevents isolating a register,
spill, predictor or call price. Final snapshots establish no Linux volatile
history, faults, concurrency, lock/IRQ/RCU safety, pointer authority, compiler
rule or WK gain. Next question: does one shared data map retain load variation?

**Raw:** `results/proto-bpf-private-continuation-repeated-loads-20261010/`.
This analysis and 23 adjacent CSVs (474,412 bytes) cover one successful KVM run
and host build/code diagnostics. Source snapshots, full logs/timings, CPU info,
BPF/native/JIT code and byte-exact archived scratch remain compressed. Archived
duplicates retire only after analysis/extracts are pushed; compressed raw stays.
Canonical IR/BTF/images are never copied.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/run.py --out results/proto-bpf-private-continuation-repeated-loads-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/extract.py --out results/proto-bpf-private-continuation-repeated-loads-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-repeated-loads
python3 experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/compare-code.py --out results/proto-bpf-private-continuation-repeated-loads-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-repeated-loads
python3 experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/timings.py --out results/proto-bpf-private-continuation-repeated-loads-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-repeated-loads
```

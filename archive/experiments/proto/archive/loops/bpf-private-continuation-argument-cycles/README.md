# Cycles of admitted private-step argument orders

**Question:** Do pointer-first and pointer-last steps with equal verifier counters
also have similar execution cost versus native builds? This follows
[argument order](../bpf-private-continuation-argument-order/README.md).

**Setup:** Six unchanged C forms use step sizes 1/4/16 and parameter orders
`(state,end,cursor,index,sum)` / `(sum,end,cursor,index,state)`. The same private
24-byte state, caller index/sum reads, returned cursor, stores and direct call
ceilings 255/64/16 remain. Eight workloads combine recurrence counts 0/112,
target distributions dominated by 0/7 and forward/random commands at 255 records.
Each timing round rotates twelve native/BPF form windows. Each window replays
four warmup invocations then 64 timed invocations, over 31 rounds. Setup, map
updates, attachment and final checks are outside the timed window. Same-kind
windows share the round's baseline, so it cancels in argument-order differences.

The native control calls a noinline empty function; the BPF control performs
`getpid` with an attached empty raw syscall BPF program. A task hardware
`cpu_cycles` perf event includes user/kernel and excludes hypervisor, recording
enabled/running durations. No scaling or sample filtering. Serialized TSC ticks
are separate. Results below are `(window cycles - control cycles)/64`, per full
255-record invocation. They include remaining entry/filter, map access, private
state, dispatch, recurrence and measurement costs, not an isolated call price.
Native entries are called through the harness's function pointer; BPF entries
run through the stock raw syscall path. Warmups replay the same inputs.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One KVM guest with one vCPU and 4 GiB boots canonical Linux 7.1.8 #10
SMP PREEMPT in place, stock verifier/JIT/budgets unchanged. `/proc/cpuinfo` reports AMD EPYC
7R12. The clocksource read returns an empty string, so its identity is unobserved;
TSC ticks are never converted to cycles or time. Host scheduling/load and actual
code addresses are uncontrolled. WK transports only this fixture: no whole-image
batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** [Timings](timings.csv), selected hot-0 forward workload, median cycles
per invocation after paired control subtraction:

| Recurrence count | Step | Native first | Native last | BPF first | BPF last |
|---|---:|---:|---:|---:|---:|
| 0 | 1 | 4,990.2 | 4,935.5 | 11,331.3 | 11,097.2 |
| 0 | 4 | 3,586.1 | 3,799.2 | 9,212.9 | 8,306.5 |
| 0 | 16 | 3,206.7 | 3,517.7 | 8,063.6 | 8,415.6 |
| 112 | 1 | 110,761.1 | 109,939.2 | 110,166.0 | 109,234.3 |
| 112 | 4 | 109,125.5 | 109,273.8 | 108,331.5 | 108,621.0 |
| 112 | 16 | 107,217.0 | 108,205.7 | 107,292.4 | 108,279.8 |

[Paired cycles](paired-cycles.csv) compare within each trial, rather than
subtracting marginal medians. For the cheap hot-0 forward workload, BPF
last-minus-first is −232.0 (middle half −252.7 to −214.3), −884.0 (−917.8 to
−863.4) and +350.4 (+304.5 to +376.2) at sizes 1/4/16. Native differences are
−52.1 (−158.4 to +17.5), +204.2 (+167.8 to +242.4) and +307.9 (+180.6 to
+366.7). Thus one argument order does not consistently win across step sizes
or native/BPF execution. Across all workloads, 6/24 BPF and 11/24 native order
comparisons have middle halves containing zero. [Native gaps](native-gap.csv)
subtract each kind's own control within trial. All 24 cheap-case middle halves
are positive, with median gaps 4,125.3–6,353.7 cycles. Heavy-case medians range
−929.7 to +2,265.4, with 12/24 middle halves containing zero. These include
entry/setup differences and are not whole-kernel performance ratios.

[Execution](execution.csv)/[checks](checks.csv): all 24,576 native and 24,576 BPF
single-invocation final checks match over counts 0–255, both recurrence cohorts,
both distributions and all four command patterns. [Timing execution](timing-execution.csv):
all 2,976 timed final snapshots match (1,488 per kind), following 190,464 timed
invocations; intermediate repetitions are not individually observed. There are
496 control windows, no multiplexed windows and no negative adjusted cycles or
ticks. Every sample and outlier is retained in [samples](samples.csv) and
[baselines](baselines.csv). Median control costs across rounds are 498.1 BPF /
250.1 native cycles per repetition; subtracting them does not remove all noise.

[Admission](admission.csv): all six forms and the empty control admit. Paired
forms reproduce the previous counters: 123,852/62,540/112,798 processed work,
total states 2,766/3,202/4,675 and peak states 246/264/374, limit 1,000,000.
Empty uses two instructions and 24 JIT bytes. [Loaded code](functions.csv),
[object comparisons](code-comparison.csv), [frames](stack.csv),
[signatures](signatures.csv)/[BTF](btf-functions.csv) and [native code](native-code.csv)
retain the preceding shape: 692/712 loaded slots; pair JIT bytes 4,049/4,049 or
4,119/4,120; entry frame 24 and step 8/24; five actual arguments and static step
linkage. Each real form has 11 loaded functions. No forty-visit form is attempted.

**What it teaches:** Equal verifier counters and frames do not predict cycle
cost. Argument placement changes physical code and measured complete-invocation
costs, whose signs depend on workload and step size. Code placement, warming,
entry paths and noisy separate windows prevent assigning this to one register,
spill, predictor or call instruction. Snapshot matches do not establish Linux
read/write history, faults, concurrency, lock/IRQ/RCU safety, independent pointer
authority, a compiler rule or WK gain. Next question: does reversing the measured
window order preserve these argument-order differences with the same loaded code?

**Raw:** `results/proto-bpf-private-continuation-argument-cycles-20261010/`. This
analysis and 19 adjacent CSVs (295,127 bytes total) cover one successful KVM run
and host build/code diagnostics. Eleven source snapshots, full stock logs,
CPU information, complete timing output, BPF/native/JIT code and byte-exact
archived scratch remain compressed. Only archived duplicate scratch retires
after the analysis and extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/run.py --out results/proto-bpf-private-continuation-argument-cycles-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/extract.py --out results/proto-bpf-private-continuation-argument-cycles-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-argument-cycles
python3 experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/compare-code.py --out results/proto-bpf-private-continuation-argument-cycles-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-argument-cycles
python3 experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/timings.py --out results/proto-bpf-private-continuation-argument-cycles-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-argument-cycles
```

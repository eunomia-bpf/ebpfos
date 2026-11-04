# Repeated loads sharing one data map

**Question:** Does load-dependent argument-order cost persist when every program
uses the same data map? This follows [separate maps](../bpf-private-continuation-repeated-loads/README.md).

**Setup:** The preceding four C forms and native compiler flags are unchanged: pointer-first
and pointer-last five-argument private steps, sizes 4/16, private state 24 bytes,
returned cursor, caller index/sum reads, call ceilings 64/16. Eight groups each
load these four entries and empty separately from one small ELF. The first
object creates `.data`; the other 39 reuse it with `bpf_map__reuse_fd` before
loading. The kernel's map IDs and each program's referenced-map count are
recorded, including empty programs which do not access data. All forty programs
stay loaded while native code and its data stay fixed.

One workload: cheap 255-record forward walk, recurrence zero, target 0 in 57/64
positions plus seven other targets. Thirty-one trials rotate groups with
`(trial + load_position) % 8`. Forward windows use `(trial + position) % 8`;
reversed windows use `(trial + 7 - position) % 8`, with precedence alternating
as `(trial + load + order_position) % 2`. Each window uses four warmups and
64 timed invocations. Fresh controls precede each group's schedule; setup,
map writes, attachment and final checks are outside timing. Only one BPF entry
is attached at a time, and none during native windows.

Task hardware perf cycles include user/kernel and exclude hypervisor, retaining
enabled/running durations. Native controls call an empty noinline function;
BPF controls run getpid through empty raw syscall BPF. Adjusted cost is
`(window - same-group same-order same-kind control)/64`, per full invocation.
Last-minus-first contrasts and changes between groups use actual windows within
trial and cancel same-kind controls. Per-form comparisons subtract each group's
own control. Serialized TSC ticks stay separate without conversion.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`, same native C/flags; C++ libbpf C API harness. One KVM
guest uses one vCPU, 4 GiB and canonical Linux 7.1.8 #10 SMP PREEMPT in place,
stock verifier/JIT/budgets. CPU reports AMD EPYC 7R12; clocksource read is empty
and its identity unobserved.
No product/kernel edits, whole-image batch or canonical IR/BTF/image copies.

**Result:** [Maps](maps.csv): all forty objects report kernel map ID 3,
array type, 4-byte key, 6,448-byte value, one entry, flags 1,024. All 32 real
programs reference exactly this one map; all eight empty programs reference none.
[Paired cycles](paired-cycles.csv), BPF last-minus-first median cycles per
255-record invocation:

| Group | Size 4 forward | Size 4 reversed | Size 16 forward | Size 16 reversed |
|---:|---:|---:|---:|---:|
| 0 | −144.4 | −127.3 | +220.5 | +224.3 |
| 1 | −80.2 | −68.4 | +377.8 | +387.9 |
| 2 | +177.3 | +186.6 | −9.2 | −26.5 |
| 3 | −88.7 | −75.0 | −690.4 | −694.4 |
| 4 | −247.8 | −246.8 | +475.8 | +490.2 |
| 5 | −276.9 | −273.4 | −303.0 | −297.5 |
| 6 | +283.1 | +289.1 | −251.2 | −256.8 |
| 7 | +394.7 | +388.2 | −194.1 | −189.1 |

All sixteen size-4 BPF middle halves exclude zero (six positive, ten negative).
Size 16 has six positive, eight negative and two containing zero. Reversing
windows preserves median signs for both sizes in all groups. Relative to
group 0, [changes in argument contrast](paired-load-change.csv) exclude zero
in 18/28 BPF middle halves, median range −932.3 to +550.3; one of 28 native
comparisons excludes zero. [Per-form load costs](load-cycles.csv) exclude zero
in 49/56 BPF and 1/56 native middle halves; BPF medians span −504.6 to +492.5.
All [order changes in argument contrast](paired-order-change.csv) contain zero;
[per-form order costs](order-cycles.csv) contain zero in 32/32 BPF and 31/32
native middle halves. Quartiles are descriptive, not confidence intervals or
proof of zero effect. [Full timings](timings.csv)/[native gaps](native-gap.csv)
retain all groups/orders. All 64 gap middle halves are positive, median gaps
+4,200.1 to +5,608.5 cycles, including different entry paths rather than
measuring a whole-kernel ratio.

[Admission](admission.csv): all forty loads admit. At sizes 4/16 pair processed
work stays 62,540/112,798, total states 3,202/4,675 and peak states 264/374,
limit 1,000,000. Real programs have 712 slots and JIT bytes 4,119 first / 4,120
last; empty has two slots and 24 bytes. [Functions](functions.csv) records all
360 addresses/byte comparisons. All 224 non-reference recurrence functions,
seven empty functions and one step are byte-identical to load 0; 83 other real
functions differ. Real entry/step/record addresses are distinct across groups.
[Object comparison](code-comparison.csv), [frames](stack.csv),
[signatures](signatures.csv)/[BTF](btf-functions.csv) and [native code](native-code.csv)
retain entry/step frames 24, five actual static step arguments, eleven loaded
functions per real program and fixed native addresses.

[Checks](checks.csv)/[execution](execution.csv): 8,192 native and 8,192 BPF
single-invocation final checks match over counts 0–255 for this one workload.
[Timing execution](timing-execution.csv): all 3,968 timed final snapshots match
(1,984 per kind), after 253,952 invocations; intermediate repetitions are not
individually observed. All [samples](samples.csv)/[992 controls](baselines.csv)
and outliers remain, with no multiplexed windows or negative adjusted cycles/ticks.
Median controls are 502.7 BPF / 249.2 native cycles per repetition.

**What it teaches:** Different data maps are not necessary for variation in
argument-order cost. With one shared map, the recurrence bodies are byte-identical
between loads, but no argument-order winner is selected. Entry/dispatch code
and placement still change. Sharing data removes varying map placement inside
this guest. Code placement, load timing, warming, predecessor windows and
host scheduling remain confounders. Native windows
labelled by group use the same code/data and expose temporal effects. Entry/filter,
map, private-state and measurement costs remain, not an isolated call price.
Final snapshots establish no Linux volatile history, faults, concurrency,
lock/IRQ/RCU safety, independent pointer authority, compiler rule or WK gain.
The separate-map guest used different code placement and a different harness;
its timing difference cannot be assigned solely to sharing. Next question: do
two timing phases with the same loaded programs and map preserve the ranking?

**Raw:** `results/proto-bpf-private-continuation-shared-map-loads-20261010/`.
This analysis and 24 adjacent CSVs (475,110 bytes) cover one successful KVM run
and host build/code diagnostics. Compressed source snapshots, stock logs, CPU
info, timing windows, native/BPF/JIT code and byte-exact archived scratch
cover this scoped run. Archived duplicates retire
only after analysis and CSVs are pushed; compressed raw remains.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/run.py --out results/proto-bpf-private-continuation-shared-map-loads-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/extract.py --out results/proto-bpf-private-continuation-shared-map-loads-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads
python3 experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/compare-code.py --out results/proto-bpf-private-continuation-shared-map-loads-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads
python3 experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/timings.py --out results/proto-bpf-private-continuation-shared-map-loads-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads
```

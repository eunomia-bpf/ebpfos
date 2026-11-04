# PoC8: native-path cost before and after task-entry support

Four real KVM boots execute only native Linux code: preceding original / task-entry / task-entry / preceding original, with case/batch/policy order reversed in the last two. The same static C++ controller and native policy object run on both retained images; no BPF object, observer, component version or task-view selection is loaded. This is the negative control missing from the [matched native/compiled task-entry study](../task-placement/analysis.md), where both forms already contained the new framework. It measures the native-path distributions on two actual retained kernels, not an isolated price for the table-pointer load or indirect call.

**Ordinary native calls:** each boot measures31 windows at each of1/16/256/4096 calls for four identical scheduler-priority query inputs: case0 max/SCHED_RR99,case1 min/SCHED_RR1,case2 max/SCHED_OTHER0,case3 min/SCHED_OTHER0. Expected values are consumed and checked inside the timed loop; only its final error check is outside. All repeated calls use libc's actual syscall entry. The table below divides the complete4096-call window by4096, including the shared clock bracket and result-check loop. [Every raw window](queries.csv), [all batch sizes/distributions](query-windows.csv).

| Direction | Case | Policy | Original median ns/call | Task-entry median ns/call | Signed delta ns/call |
|---|---:|---:|---:|---:|---:|
| forward | 0 | 2 | 50.717 | 49.100 | -1.616 |
| forward | 1 | 2 | 51.564 | 49.476 | -2.088 |
| forward | 2 | 0 | 53.278 | 49.247 | -4.031 |
| forward | 3 | 0 | 51.837 | 49.066 | -2.771 |
| reverse | 0 | 2 | 50.616 | 49.100 | -1.516 |
| reverse | 1 | 2 | 50.616 | 49.176 | -1.441 |
| reverse | 2 | 0 | 51.903 | 50.250 | -1.653 |
| reverse | 3 | 0 | 50.619 | 48.902 | -1.716 |

The large-batch signed deltas span-4.031..-1.441ns/call;single-call-window deltas span-20.0..10.0ns. Table rounding is display only; the CSV retains exact division, not a claim of sub-nanosecond measurement accuracy. [All signed query comparisons](query-contrasts.csv) retain order and batch sensitivity. These are observed elapsed-loop differences, not exact kernel-function prices or proof that equal rounded medians mean zero overhead. Larger batches amortize the clock reader but can include more interruptions; their maxima remain separately visible. No clock or sham timing is subtracted, no best batch is selected, and no stationary-noise model or confidence interval is inferred from31 windows.

**Successful allocation:** the same two native scalar hint policies used by RT are computed inside the same monotonic bracket as each native mmap call. Backing pages are populated beforehand, and exact hint/length/prot/flags/offset/fd/map-limit/pre-call-VMA keys match across all four boots for744 calls;0 unmatched calls remain explicit. Every map succeeds at the exact adjusted address, backing bytes are checked/changed/restored outside the operation timer, then successful munmap is separately timed. Sizes are12,288/28,672/2,093,056 bytes. [Full allocation rows](allocations.csv), [matching keys](matched-inputs.csv), [teardown](teardown.csv).

| Direction | Policy | Length | Original median ns | Task-entry median ns | Signed delta ns |
|---|---:|---:|---:|---:|---:|
| forward | 0 | 12288 | 1460 | 1330 | -130 |
| forward | 0 | 28672 | 1770 | 1240 | -530 |
| forward | 0 | 2093056 | 1880 | 1271 | -609 |
| forward | 1 | 12288 | 1710 | 1230 | -480 |
| forward | 1 | 28672 | 1310 | 1260 | -50 |
| forward | 1 | 2093056 | 1350 | 1270 | -80 |
| reverse | 0 | 12288 | 1320 | 1240 | -80 |
| reverse | 0 | 28672 | 1340 | 1730 | 390 |
| reverse | 0 | 2093056 | 1890 | 1260 | -630 |
| reverse | 1 | 12288 | 2050 | 1380 | -670 |
| reverse | 1 | 28672 | 1890 | 1930 | 40 |
| reverse | 1 | 2093056 | 1860 | 1760 | -100 |

All primary intervals use checked `clock_gettime(CLOCK_MONOTONIC)` with actual TSC readbacks;return errors terminate the controller and extraction rejects nonpositive/backward primary intervals. The separate direct clock syscall diagnosis is in [clock controls](clock-controls.csv). RT's earlier same-mm fixture logged zero intervals; here every direct CLOCK_MONOTONIC syscall returns success. This does not test that fixture's different RAW clock/raw-worker path or establish its failure cause. Clock ID, call interface and actual result remain distinct, and zero timers are never accepted. Empty brackets and their tails remain without subtraction. CPU affinity and both endpoints are guest CPU0; host placement/frequency, scheduling and kernel state remain uncontrolled. Two host-only mutations of real CSV timing rows (zero duration and backward clock) are both rejected. [Controls](extractor-controls.csv) are extractor diagnostics, not extra KVM executions.

The kernels differ as frozen bundles. The preceding aa83 image has Linux's earlier syscall dispatcher; task-entry4ef3 uses its table-pointer/indexed indirect-call path even for native targets. Both are retained L1 Linux7.1.8 builds, not unmodified upstream-stock kernels, and both share the inherited verifier extensions/2048 versus upstream256 subprogram ceiling (no verification is requested here). Other relink/layout/state changes in those bundles and cross-boot variation prevent attributing every signed difference to one instruction. [Exact image identities and versions](attempts.csv). This native-only control cannot price compiled bodies, demonstrate process selection, or add an agent policy benefit. The earlier task-entry and [horizon-aware agent](../../../../../experiments/eval/agent-evolution/horizon/analysis.md) evidence retains those separate scopes.

All15892 checks pass across2167024 real query syscalls and744 successful mappings. All mapping counts restore, with preserved backing contents. There are zero BPF loads, task selections, compiled executions or new whole-image names. No kernel, JIT, verifier, budget, policy compiler or KOperation changes. [Counts](counts.csv), [checks](checks.csv). Current whole-image census/RT list publication and the twelve-hour coverage cadence continue independently.

Raw:`results/wk-native-entry-cost-20261017T095109Z/`;compressed controller/source/native policy, exact build commands, real QEMU image commands/serial, actual return/clock diagnostics and every timing/check row. Four CPUs/2GiB in every boot. No canonical IR/BTF/image copies. Reproduce with`run.py --prepare`,then the four labels/images and reversal flags in the frozen plan,then`report.py --raw RAW --out OUT`.

After result commit`6c1c28696` was pushed, the owned native-entry build and older horizon raw directory were retired. Prepared/guest archive members were byte-compared against the owned build;older analysis and CSVs matched origin/main before removal. [Retirements](retirements.csv) record regular-file allocation, not exclusive filesystem savings. The latest task-placement/native-entry compressed raw runs, required frozen agent inputs, borrowed images/SDK and active census remain.

# BusyBox address randomization: native call linking and held replacement

`randomize_page` now runs from verified eBPF at its real Linux entry and switches
between two compiled versions during BusyBox exec. This adds one entry to the
previous nine groups: **19/1,012 BusyBox entries (1.88%), ten groups, 20 distinct
original Linux bodies**, with 80 held switches across the complete workload.
The admitted native RNG dependency receives no replacement credit.

The target was chosen from WK's completed open-boundary table
`archive/history/wk-runs/wk-busybox-open-scope-20261015T003254Z-result/functions.csv`.
It is admitted there, runs during BusyBox exec, has a small scalar interface,
and exercises the native-call boundary that refused the preceding RNG entry
experiment. Its extracted original bitcode is byte-identical to
`results/rt-busybox-random-20261014-07/random-original.bc.gz`. No Linux source
algorithm was rewritten. The [recipe](random-link-README.md) describes the
component objects, compiled C manager, native dependency and diagnostic hold.

Two native L1 changes were needed. The declared native set now registers for
component replacement entries as well as component syscall programs. Ordinary
observers remain excluded, and normal kfunc prototype, pointer, reference,
sleepability and capability checks remain. The original `get_random_u64` call
resolves against the execution image's BTF FUNC 48117, prototype 1102, zero
arguments. The source entry is FUNC 57434, prototype 24504, two scalar arguments.
Both versions retain a direct `.ksyms` call; no symbol lookup occurs per call.

The first image registered both hooks successfully but still refused the RNG
call after 139 processed instructions. Two temporary diagnostic images traced
the filters without changing their verdicts. The native filter saw program
kind 26, replacement attachment 59, component enabled and sleepable disabled,
and returned zero. The existing per-CPU store filter returned one for the
unrelated RNG ID. The arithmetic filter had the same unconditional context
check in its source. Both now test membership in their own ID sets before
applying that check. Their allowed contexts, instruction implementations,
memory proofs and budgets are unchanged; no new KOperation was built.
[Filter decisions](../../../archive/experiments/rt-component-runtime/native-entry/random-link-data/filter-decisions.csv) retain the observed
failure. Twelve final load-only controls check store, register-store and add:
marked raw and syscall contexts reach the ordinary rejection of a deliberately
invalid per-CPU template; unmarked raw and ordinary observers still refuse the
registration. None executes an instruction under test.

Separate native and compiled guests run the same workloads on four KVM CPUs
with 1 GiB RAM. Both complete. The new compiled group completes 9,232 calls,
including 9,136 BusyBox calls, split equally between its versions. Each version
completes four held calls; every held call records the old version at both ends.
All eight switches preserve the other nine journals and advance to epoch nine.
Removal reaches ABSENT at epoch ten, independently of the other groups. The
compiled controller compares the stopped observations immediately across the
post-removal workload and returns zero. The native observer sees 9,249 calls,
including the 17 calls in that workload after the compiled entry is removed;
these differently scoped totals are not equated.

All 64 native and 128 compiled source samples match exactly one observed RNG
return from that task inside the call's timestamp interval. Every returned page
satisfies the exact congruence with that call's random word and range. The
observed input is start 6,352,896 and range 1,073,741,824 in both guests. Each RNG
trace sees 27,459 calls and stores its first 8,192; all selected source samples
are within that retained window. No equality between independent guests' random
words is assumed. BusyBox output agrees for every trial and the absence workload.

The [timings](../../../archive/experiments/rt-component-runtime/native-entry/random-link-data/timings.csv) give the new held-switch latency:
minimum 220.300 ms, median **434.745 ms**, maximum 441.088 ms. This includes the
diagnostic hold, quiescence, publication and transport. Instrumented source-call
medians are **0.340 µs native, 37.495 µs compiled v1 and 37.640 µs compiled v2**.
Those intervals exclude the hold but include the source call, context reads and
tracing instrumentation. They do not isolate the runtime's contribution and do
not establish zero ordinary-call overhead. The excess instrumented duration
remains an open performance issue.

The final report passes **473 new checks**, plus 104 preceding signal-effect
checks, 103 signal-entry checks and the inherited component protocols. Its 56
CSVs occupy 98,028 bytes. The 82 executable sections in the preceding 18 objects
are unchanged.

The new descriptors have 351/353 instruction slots, four subprograms and
1,756/1,766 JIT bytes. Admission processes 5,761/5,771 instructions; the manager
processes 4,158. The stock limit remains 1,000,000. A fresh preceding
signal-effect pair on this same image supplies the regression comparison:
all 18 preceding component objects retain identical executable sections.
The signal source and its write tables remain identical. The manager changes to add the tenth dispatch group.
The earlier signal delivery, refused-publication, failed inverse/retry,
member-lifetime, timestamp and remaining component protocols all pass again.
The manager comparison is reported separately, rather than labeled unchanged.

The first report attempt incorrectly compared the trial-seven counters with
the final counters: live work between those snapshots legitimately changes
observations before removal. That comparison was removed. The immediate
pre/post-absence assertion in the already executed controller and complete
call accounting remain. The failed report is retained. The first context-control
fixture also left register two unset for register-store/add; its corrected run
initializes that scalar and reaches the intended invalid-template check.

Compressed raw output is retained under:

- `results/rt-random-native-image-20261015-01/`: initial native registration link.
- `results/rt-busybox-random-link-20261015-01/`: complete native workload and real compiled load refusal; no replacement credit.
- `results/rt-random-native-registry-20261015-01/`: KVM registration readback.
- `results/rt-random-filter-diagnostic-20261015-01/` and `-02/`: exact context and rejecting-filter diagnostics, with temporary sources.
- `results/rt-random-native-image-20261015-02/`: repaired scoped link, retained images/native objects and round-trip archive readback.
- `results/rt-busybox-random-link-20261015-02/`: final native/compiled pair, source and compiler snapshots, failed initial report and final extraction.
- `results/rt-random-link-regression-20261015-01/`: fresh preceding native/compiled pair on the repaired image.
- `results/rt-random-filter-contexts-20261015-01/` and `-02/`: initial and corrected context controls; only the second receives template-check credit.

The final image SHA-256 is
`ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134`.
It retains the configured Linux 7.1.8 #6 native bodies and the previous L1
replacement substrate, with three scoped source overlays on kernel 948cc21f6.
The two component versions use the project's frozen LLVM 18 compiler pipeline;
Clang 18.1.3 builds the C++ guest controller and L1 C objects. No whole-image eBPF batch ran,
and no canonical IR, BTF or image was copied.

This is selected-entry execution on the native-boundary stage, not an all-eBPF
BusyBox boot. Complete source callback/timer/work ledgers, layout migration with
all users republished and rollback, aliases, saved frames, physical retirement,
and zero ordinary-call cost remain open. The owned step build is retired after
its code and extracted evidence are pushed.

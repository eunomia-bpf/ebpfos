# Entry-count measurement, 2026-10-12

The completed separate native/eBPF KVM executions in
`results/proto-entry-drain-scaling-20261012-07/` match all 13,635 observations.
Three independently loaded copies of the same object admit: 422 BPF
instruction slots, 2,146 total JIT bytes, 6,216 bytes of fixture storage,
53,431 processed instructions and 2,276 verifier states per load. All eight
public runtime functions receive named independent successes. The processed
limit is 1,000,000. Their complete level-two logs are each 37,985,516 bytes
before compression. The image, compiler, runtime snapshots and actual QEMU
commands are retained compressed; four vCPUs and 1 GiB guest RAM are used,
with the controller pinned to CPU zero. This is the existing L1 image named
in the README, with no new verifier extension or changed budget.

Each trial constructs 128 stable private binding/slot records outside the
measured protocol and operates on the selected 8, 32 or 128 entries. Held
trials reserve every selected slot through `ebpfos_execution_begin_bound`.
The controller closes every binding, starts a scan at the current inventory
generation, considers each slot and finishes. Held scans count every blocker
and return `-EBUSY`; idle scans succeed. A late reservation returns `-EAGAIN`
without changing any binding or slot. Held records complete through
`ebpfos_execution_change` while admission remains closed; the new complete
scan succeeds. Reopen preserves the code version and completed work.

Every observation checks all 128 bindings and records, including untouched
slots, retained incarnations, exact holder kinds and writer generation.
Generation advances twice per successful close, reserve, completion and
reopen. Scanning and refused late entries do not mutate inventory membership.
The native and compiled CSVs agree byte-for-byte, including scan results,
counts and generations. The scripted holders represent outstanding pending
entries; no actual blocked application threads or concurrency are timed.

The source fixture has bounded loops over its known array. Initial ordinary
inlining nevertheless repeats all runtime record predicates during loop
verification: attempt `-02/` rejects at 1,000,001 instructions. Keeping the
actual runtime functions as independently verified globals eliminates that
repetition, but attempt `-03/` rejects a nullable binding argument before its
atomic read. `contracts.cpp` adds fourteen ordinary BTF `arg:nonnull` tags to
pointer formals of the selected public callees. These constrain every caller
and establish callee preconditions; they add no LLVM `nonnull` or
`dereferenceable` optimization attributes. Their byte extents still come from
ordinary record BTF. The deliberately NULL inventory call in `-05/` and the
final `-07/null/` is rejected as `arg#0 is expected to be non-NULL`, before
execution. The tool and annotations stay in this prototype.

Attempt `-01/` stops at a C++ type/global name collision before KVM. Attempts
`-04/` and `-05/` execute successfully at log level one, but retain only the
last named global success. An extraction assertion refuses to infer all
independent checks; its retained log is `-05/initial-extraction.log.gz`.
Attempt `-06/` retains all eight named successes but returns `ENOSPC` with a
32-MiB rotating log, so its BPF entry never executes. Increasing only the
logging buffer to 64 MiB yields final `-07/`'s complete logs and successful
loads. No missing result becomes a rejection or an executed comparison.

The [summary CSV](measurements.csv) reports medians of the three loaded-copy
medians; [timings](timings.csv) retain per-copy quartiles, 95th percentiles and
empty-phase corrections. There are 101 trials per copy, size and holder
condition; sizes rotate between copies. BPF timings use `bpf_ktime_get_ns`,
while native timings use `clock_gettime(CLOCK_MONOTONIC)`. Guest boot logs
select `tsc-early`. Both timers include their own read overhead; neither
includes the controller's syscall or map lookup. Empty phases estimate that
overhead, and corrections are retained alongside unadjusted measurements.
The 6,620-ns idle total at 128 bindings spans 6,590–6,670 ns across copy
medians. Held-record inspection is slightly slower after completion because
those records retain a task kind and incarnation rather than all-zero fields.
Native total medians are retained as a separate execution control; these
observations do not establish a whole-kernel native/BPF performance ratio.

Close and reopen each acquire/release the same inventory writer once per
entry. The measured scaling therefore follows these repeated transactions,
not an O(1) component-wide gate. Inspection counts inventory records, which
need not equal entry count in a real component. The reported totals exclude
reservation, the initially blocked scan, record completion and the waiting
time of real callers. They also exclude code publication, executable-reference
retirement and all safety arguments about complete discovery of live tasks.
A component integration must supply its actual inventory and binding set;
this experiment measures the existing compiled primitives on a stable set.

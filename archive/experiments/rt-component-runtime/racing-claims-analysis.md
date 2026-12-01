# Concurrent claims after allocator layout publication

Two independent callers now contend for the same accepted allocator input after
the layout epoch publishes. Separate native and compiled KVM guests obtain
**one positive claim and one `-EBUSY` in each of eight pairs**. One pending
execution reservation survives old descriptor removal, then executes and
completes the input once. Each complete workload finishes 168 inputs and 336
original Linux calls with zero unexpected failures. Live BusyBox binding remains
open.

## Implementation and scope

The component remains admitted Linux `pcpu_block_update`, with two entries per
independently loaded object and four supplied CPU-local records. The preceding
[producer step](racing-arrivals-analysis.md) exercises acceptance across migration
cancellation. `--racing-claims` retains those loading, drain, journal rollback,
generated migration and producer tests, replacing the queued input's sequential
successful claim and duplicate check with two real calling threads.

Product `ebpfos_arrival_begin_bound` takes the inventory writer, checks the
live binding and input ticket, reserves execution and marks the input claimed
before releasing the writer. Each caller receives its own scalar reply through
the already corrected compiled command context. The C++ controller releases
both contenders on distinct CPUs behind a common barrier, retries only
`-EAGAIN`, and observes shared storage after joining both threads. No host mutex
serializes their actual command calls.

Both contenders use the same input and logical entry slot. Claims through
distinct execution slots, general producer discovery and arbitrary scheduling
histories remain untested. No product policy, compiler pass, kernel, native-set
entry or KOperation changes. Runtime operations execute in compiled C built by
the project's pipeline; native Linux runs separately.

## Conservation and one execution

For every pair, extraction checks both actual replies against the complete
input and execution records. Arguments, operation identity and acceptance
ticket remain unchanged. The record gains the winning writer ticket and
claimed state. The inventory advances exactly four generations: one successful
transition and one refused duplicate. The slot gains one incarnation, a pending
holder and the published code version. Neither claim executes the algorithm.

The controller retires the drained old graph, closes both actual old descriptors
and confirms their file descriptors are invalid. The complete claimed input
and its new pending binding remain unchanged across those closes. The selected
entry executes the two original Linux calls and completes once. Its source
count advances by exactly two; replay and stale-completion controls still refuse.

Native and compiled guests choose different winning actors in trials 2 and 3,
while their complete resulting claim states match. One native contender records
an initial writer `-EAGAIN` before `-EBUSY`; all replies and attempts are retained.
These finite results prove neither fairness nor a production retry deadline.
The three second watchdog is diagnostic; failure would stop before executing
the affected source input.

## Execution and differential comparison

Raw pair: `results/rt-racing-claims-20261013-02/`. Both controller and BusyBox
workload exits are zero in each guest.

| Observation per guest | Count |
|---|---:|
| Concurrent claim pairs / winners / busy refusals | 8 / 8 / 8 |
| Producer pairs / initially deferred offers | 8 / 16 |
| Accepted / completed inputs / original Linux calls | 168 / 168 / 336 |
| Source loads / closes / rejected second entries | 26 / 26 / 8 |
| Publications / two-source drains / remaining-call refusals | 9 / 8 / 24 |
| Complete holder / input / object observations | 32 / 784 / 58 |
| Copy cancellations / inverse refusals / partial journal reversals | 8 / 4 / 8 |
| Residual registration targets / unexpected failures | 0 / 0 |

Sixteen complete native/compiled streams match byte-for-byte, including claim
states and verdict. The remaining two, inputs and completed operations, use
the preceding projection of only the independent producers' opaque acceptance
tickets. The claim winner's ticket and execution bytes are not projected.
Each guest's real producer tickets, preservation and completion are checked
independently; both full unprojected histories are committed.

All sixteen preceding component streams also match the pushed producer pair,
`results/rt-racing-arrivals-20261013-02/`, for each guest, using that same limited
projection on the two producer-ticket streams. Concurrent calls preserve the
preceding operation, publication, CPU, journal and holder histories.

The already executed manager regression
`results/rt-racing-runtime-regression-20261013-01/` is rechecked from its retained
raw archives against `results/rt-percpu-runtime-20261013-03/`. All 18 streams
per guest remain equal. This is retained evidence, not a new manager-handover
guest run in this step. The CSV records 68 baseline comparisons in total.

## Admission and failed attempts

Both complete source component objects and their original provider pair remain
byte-identical. Manager executable ELF sections and their relocations match
the producer pair. Its whole object differs because the generated migration's
debug source directory names the new run. LLVM IR differs only in that directory
and its module file name. The first extraction failed its whole-object assertion;
the report now records full-object inequality and executable-section equality
separately. That correction supplies no new guest result or code change.

The manager still processes 10,450 instructions under the unchanged 1,000,000
work limit. Source entries retain 525/526 submitted instructions, 545/546 final
kernel slots and six functions. Raw logs retain actual named source-global
checks and rejected second-entry loads. The 156 admission rows cover this pair
and the retained regression; the latter rows are historical. No original-function
admission gain is claimed.

`results/rt-racing-claims-20261013-01/` stops before any guest. Clang rejects a
conditional compilation branch followed by a same-line unconditional check with
`-Werror,-Wmisleading-indentation`. Separating the guarded call and unconditional
check repairs the controller without weakening warnings. Frozen failed input
and build logs remain compressed; the attempt CSV records no guest execution.
Expanded failed work is archived after analysis and extracts are pushed.

Both new guests use four CPUs and 1 GiB on L1 Linux 7.1.8 SMP PREEMPT, built
with Clang/LLD 18.1.3, image SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Runtime C and original source use the retained project LLVM compiler; the C++
bootstrap uses libbpf's C API. Canonical IR, BTF and images are read in place.
No whole-image batch runs in this workstream.

Workload traces record 8,958/11,140 native/compiled Linux allocator calls,
including 5,366/7,491 BusyBox calls, with no recorded `LOST`. Those workload
calls are separate from the 336 private component calls. The test does not
bind BusyBox's live kernel entries to this component. WK still reports
55/1,012 BusyBox-path functions admitted with closure; source caller closure,
live binding and the 80% replaceable-share target remain open.

## Timing and extracts

Separately booted guests share a host; all samples are retained.

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Complete source preparation | 42.5427565 ms | 26.693580 ms | 8 |
| Source layout publication | 1.195 us | 27.250 us | 8 |
| Source closed interval through publication | 1.168986 ms | 1.959065 ms | 8 |
| Old source retirement | 144.413 us | 112.295 us | 8 |
| Accepted ordinary source entry | 237.685 us | 413.570 us | 128 |

Ordinary timing includes transport, CPU pinning, input/reservation checks, map
reads and CSV writes. It is not bare Linux-call timing or zero-overhead evidence.
Unchanged direct source objects contain no added switch lookup or accounting.
Differences from earlier runs are not attributed to an optimization. Claim
attempts are counted, not separately timed.

`racing-claims-*.csv` contains complete claim records, replies and attempt counts,
both raw input histories, component state, code comparisons, real admission
logs and program identities, timings, traces, baseline checks and the failed
host attempt. Every CSV is below 1 MB. The README provides commands.

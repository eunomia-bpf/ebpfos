# Two input producers across allocator rollback and replacement

The admitted allocator runtime now has a KVM differential test with two
independent input producers retrying when migration releases its writer.
Separate native and compiled guests complete **168 component entries and 336
original Linux calls**. Every accepted input keeps its own reply and completes
once through cancellation, failed publication, successful layout change and
old descriptor removal. A shared reply field reproducibly gives one producer
another producer's ticket; the runtime refuses that stale claim without losing
the waiting input. Live BusyBox entry replacement remains zero.

## Component and implementation

The selected component remains `pcpu_block_update`, an admitted Linux allocator
helper reached on real Linux allocation paths. It owns the tested allocator
record and has two exported diagnostic entries in each separately loaded
component object. The prior [joint drain](entry-set-concurrent-analysis.md) and
[runtime handover](percpu-runtime-analysis.md) steps establish the starting
point: two retained source pointers, four CPU-local objects, complete-entry
publication, a generated layout migration, checked journal reversal and actual
descriptor closure. This step exercises concurrent acceptance against those
existing product operations; it does not add a new allocator implementation.

Product `runtime/link/compiled/arrival.c` already returns a scalar to each caller and
serializes acceptance and claims with the execution inventory's atomic writer.
The command entry in `entry_set_fixture.c` previously put that result in one
shared data field. That transport was sufficient for its single controlling
caller, but cannot identify two concurrent callers' replies. In the new mode,
the compiled C entry stores the reply in that command's request context.
The stock syscall test interface copies this context back to its own caller
after execution (`kernel/kernel/bpf/syscall.c`, `bpf_prog_test_run_syscall`).
No kernel extension, native routing bridge or new KOperation is involved.

The C++ controller's concurrent command operation returns this private reply
without reading the shared data map. It reads complete state only after both
producer threads have joined. The separate native oracle uses the same private
request storage, preventing a native data race in observation. Source algorithms,
runtime acceptance policy, writer operations and generated migrations remain
unchanged. Both entire source component objects, including entry wrappers, are
byte-identical to the preceding joint-drain objects; the original provider pair
is also byte-identical. Original calls remain direct subprogram calls.

## Concurrent acceptance and conservation

Each of eight trials first finishes the two actual held old source calls and
drains their complete supplied inventory. A previously accepted third input
waits. The manager starts migration and copies the first of four CPU records.
Both producers then offer different scalar operations in distinct arrival
records. Each first attempt returns `-EAGAIN` behind the migration writer.
After both refusals are observed, both threads are permitted to retry and the
controlling thread aborts migration. The abort returns `-EIO` and releases the
writer; each producer obtains a different positive ticket matching its actual
stored record. Scheduling can choose either acceptance order.

Occupied-record attempts refuse replacement of either accepted input. The test
then exercises partial registration-publication rollback and the existing
layout inverse refusal. It copies every supplied CPU object, publishes both
entries, their journal and one shared layout in one epoch, and closes the old
descriptors. Both newly accepted records retain identical arguments, operation
identity, ticket and waiting state at all four observations: acceptance, failed
publication reversal, successful layout publication and old descriptor closure.
Their selected source entries execute and complete each operation exactly once.
The 128 BusyBox-generated scalar requests also complete.

This is two concurrent producers retrying across writer release, not a proof of
every possible scheduling history. Four CPUs, three input records and the
inventory are explicitly supplied fixture resources. It does not discover
general Linux input producers, suspended tasks, IRQ frames or escaped aliases.

## Shared reply counterexample

`results/rt-racing-response-20261013-01/` runs both KVM guests with the
diagnostic shared field restored. Atomic stores avoid introducing a native C
data race. Each guest records two distinct accepted tickets but one shared
reply; at least one caller would receive a reply different from its own ticket.
This first diagnostic stops before dispatch and makes no dispatch claim.

`results/rt-racing-response-20261013-02/` extends that diagnostic to actual
claims. After the copied cancellation, the controller reopens the unchanged old
graph and tries both claims using the captured shared reply. Each guest reports
one stale dispatch: `-ESTALE`, still waiting, no execution reservation. The
matching ticket claims its own record and holds a pending reservation. No
incorrectly claimed source body executes. Both diagnostics intentionally exit
12; terminating the still-running workload producer produces cleanup exit 143.
Their zero failure counts mean the expected counterexample was observed, not
that either workload completed.

The corrected pair gives each caller its actual scalar reply. The observation
failure was at the compiled command boundary; the product runtime's existing
ticket check already prevented claiming another record. The existing return
channel lesson records why an atomic singleton still cannot serve concurrent
calls.

## Execution, admission and differential scope

Successful raw pair: `results/rt-racing-arrivals-20261013-02/`. Both controllers
and BusyBox workloads exit zero. Per guest:

| Observation | Count |
|---|---:|
| Producer pairs / initially blocked offers | 8 / 16 |
| Accepted / completed inputs / original Linux calls | 168 / 168 / 336 |
| Source loads / closes / rejected second entries | 26 / 26 / 8 |
| Publications / two-source drains / remaining-call refusals | 9 / 8 / 24 |
| Complete holder / arrival / object observations | 32 / 784 / 58 |
| Copy cancellations / inverse refusals / partial journal reversals | 8 / 4 / 8 |
| Occupied-record / stale-entry / stale-completion refusals | 672 / 165 / 330 |
| Residual registration targets / unexpected failures | 0 / 0 |

Fourteen complete differential streams match byte-for-byte. The arrival and
operation streams match after projecting only the two producers' opaque
acceptance tickets, whose order is legitimately chosen by concurrent execution.
This projection changes only the ticket column and its eight bytes in the full
arrival record. Arguments, operation identities, claim tickets, states, holder
records, CPU matrices and returned values are compared unchanged. Independently
for each guest, extraction checks the real returned tickets against complete
stored records, distinct consecutive writer tickets, preservation at all four
waiting observations and exactly one matching completion. Both guests' full
unprojected records are committed in `racing-arrivals-arrival-raw.csv` and
`racing-arrivals-operation-raw.csv`; no ticket is erased from the evidence.

The compiled manager processes **10,450 instructions** under the unchanged
1,000,000 work limit. Source entries retain 525/526 submitted instructions,
545/546 final kernel slots and six functions. Verifier logs retain the original
named global-function checks and all eight second-entry rejection controls.
No compiler pass, verifier change or original-function admission gain lands.

Both guests use four CPUs and 1 GiB on the existing L1 Linux 7.1.8 SMP PREEMPT
image built with Clang/LLD 18.1.3, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Runtime C is compiled by the retained project LLVM pipeline. C++ uses libbpf's
C API for ELF/BTF preparation and the test transport. Canonical IR, BTF and the
image are read in place. Native Linux runs in a separate guest; compiled source
calls have no native fallback.

Workload traces contain 12,197/12,089 native/compiled Linux allocator calls,
including 7,017/8,319 BusyBox calls, with no recorded `LOST`. Those host-kernel
workload calls are separate from the 336 private component calls. General source
caller closure, live Linux syscall/operations binding, cross-loaded direct-call
patching, complete object/reference/effect discovery and final physical data
reclamation remain open. This test does not increase the replaceable share of
BusyBox-path functions.

## Timing, regression and incomplete attempt

The separately booted guests share a host. All samples remain in the CSV; no
cross-run difference is attributed to an optimization.

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Complete source preparation | 124.131275 ms | 42.589300 ms | 8 |
| Source layout publication | 24.685 us | 29.445 us | 8 |
| Source closed interval through publication | 3.765840 ms | 1.972680 ms | 8 |
| Old source retirement | 1.725100 ms | 111.385 us | 8 |
| Accepted ordinary source entry | 335.430 us | 318.870 us | 128 |

The closed interval includes producer retries, cancellation, inverse and journal
refusal controls, held-source completion and observations. Ordinary entry timing
includes command transport, CPU pinning, input/reservation checks, map reads and
CSV writes. Its compiled maximum is 1.048736790 seconds. These measurements do
not establish zero ordinary-call overhead; the unchanged direct source objects
contain no added switch lookup or accounting.

`results/rt-racing-runtime-regression-20261013-01/` passes separate native/eBPF
KVM: nine manager loads/closes, eight replacements, four held manager calls,
four saved successful continuations and 160 entries/320 original calls. All
18 complete streams in each guest match pushed
`results/rt-percpu-runtime-20261013-03/`, producing 36 regression comparisons.

`results/rt-racing-arrivals-20261013-01/` completed its native run with 168
entries/336 original calls and zero exits. The compiled serial output contains
the result-archive beginning and an incomplete encoded archive, without its end
or a parsed control exit. The runner was no longer present when inspected.
The interruption's cause is unobserved; compiled completion is not claimed.
The fresh complete pair is run 02. Compressed orchestration logs and the initial
serial prefix are retained; expanded interrupted work is archived only after
this analysis and extracts are pushed.

`racing-arrivals-*.csv` contains verdicts, real offers and tickets, stale claims,
both raw input histories, full CPU/holder/journal/migration observations,
admission logs, program identities, timings, traces, regression comparisons and
the incomplete attempt. Each CSV is below 1 MB. The README provides commands.

# Discarding a prepared time component with old calls and accepted input

The compiled runtime can discard an admitted, unpublished time component while
an old entry remains active, reopen the unchanged old entries, and retain an
accepted BusyBox input through a fresh replacement. Separate native/eBPF KVM
guests pass eight such aborts and eight successful layout switches. Each input
relinquishes two unexecuted old reservations and executes once after publication.
Fresh candidates reuse the discarded descriptor number in all sixteen measured
native/eBPF trials; stale runtime handles cannot close them or reopen old entries.
All admitted runtime and source executable sections remain unchanged.

## Compiled behavior and source scope

The component remains Linux's exported `set_normalized_timespec64`, the
closure-complete BusyBox-path function selected from WK row 6180. It owns the
two fields it writes in its caller's time record. Its private component entries
use 16/24-byte layouts, direct calls to the source subprograms, and the existing
BTF-generated forward/reverse copies. The preceding
[failed-load analysis](time-load-failure-analysis.md) records the actual source,
typed linking, registration and arrival contracts. Native Linux runs separately
with the original function extracted alone from canonical IR, including its
original normalization loops. The compiled guest uses the exact retained WK
prepared function through the project passes. Policy remains C compiled to
verified eBPF; C++ prepares objects and arranges/observes calls, and Python only
orchestrates and reports. No kernel change, verifier extension or KOperation
is added.

Each trial first runs the preceding rejected-load schedule with an old component
entry held after its source writes, admission closed and the sixteenth actual
BusyBox FIFO request accepted. The stock verifier refuses the invalid opcode
or uninitialized-register input; a valid retry loads a candidate. The diagnostic
then changes one word of that unpublished candidate's supplied layout contract.
Compiled typed selection returns `EPROTO`, leaving both live registration routes,
owned layouts, old reference and executing holder unchanged. This is a supplied
contract fault, not a changed source body or physical layout.

The existing `ebpfos_program_release_effects` closes this prepared candidate
without draining an unrelated old call. Its registration records were never
applied, so it changes no live route. Reference handle/descriptor/state clear;
the unapplied cold ledger remains metadata until fresh preparation rebuilds it.
Actual execution on the closed descriptor returns `EBADF`; duplicate release
and using its handle against the old reference return `ESTALE`. A wrong-version
reopen also refuses. The old program still returns actual program information
and its original execution-slot bytes remain equal.

The compiled reopen operation changes only the current binding's admission
flag under the inventory writer. With the old executing holder still present,
the accepted input claims the reopened old registration and a pending frame.
Reclosing entries and scanning observes both holders; old-code release returns
`EBUSY`. The input then relinquishes its unexecuted selection through the compiled
deferral API. Its complete scalar arguments, operation and acceptance remain
equal, its pending holder clears, and the original old holder remains. A duplicate
deferral refuses. No source call runs for this tentative claim, so no completed
effect or value is replayed. Source work on the shared private record stays
serialized until the held old entry returns.

Closing the candidate's preparation object leaves both manager-owned layout
maps resident. Fresh preparation loads the same emitted candidate under a new
runtime handle. The actual descriptor number is reused in every measured pair,
but a delayed release carrying the discarded handle returns `ESTALE` before any
owner-prefix change. Later publication uses the existing quiescence, migration,
cancellation and partial-registration rollback schedule. A delayed reopen naming
the earlier old version also refuses and preserves the published binding,
registrations, input and both complete layouts. The conserved request claims
the fresh registration, executes once and completes before acknowledgement.
No pre-switch object/input snapshot is restored.

## Executed runs and evidence

- [rt-time-prepared-abort-20261013-01](../../results/rt-time-prepared-abort-20261013-01/):
  native/eBPF guests both return zero for control and workload. Each loads and
  closes seventeen distinct programs, publishes nine times, discards eight
  prepared candidates and reopens eight old entries with an active holder.
  All 160 original source calls and eight held entries complete. Eight accepted
  FIFO operations undergo sixteen pre-execution deferrals, then eight source
  executions, completions and acknowledgements. The workflow has 333 expected
  lifecycle refusals plus eight separately counted stock rejected loads, eight
  partial-publication rollbacks, four refused reverse copies and nine refused
  inverse removals. Final -99/999999999 survives code removal.
- [rt-time-prepared-abort-load-regression-20261013-01](../../results/rt-time-prepared-abort-load-regression-20261013-01/):
  fresh preceding failed-load native/eBPF guests both pass. All eleven histories
  and five executable sections equal `rt-time-load-failure-20261013-01`, retaining
  its nine loads/closes/publications, 237 lifecycle refusals and eight deferrals.

Both builds, all four guests and the first extraction pass; there is no unexpected
counterexample in this step. Both compressed work archives and raw guest logs
remain. Each new guest retains seventeen separate successful-load verifier logs,
eight rejection logs and one compiled-manager admission log where applicable.
Successful-load filenames include the monotonically allocated runtime handle,
so the discard/retry loads keep separate evidence.

[extract_time_prepared_abort.py](extract_time_prepared_abort.py) emits sixteen
adjacent `time-prepared-abort-*.csv` tables, largest 666,325 bytes. Its **51**
comparisons include thirteen complete fresh native/eBPF streams, eleven unchanged
fresh/retained preceding failed-load streams, one complete unchanged 160-call
source stream, ten unchanged executable comparisons, ten unchanged generated
migration/source-relayout/BTF-contract comparisons, four exact selected-IR
comparisons and two unchanged BusyBox-producer comparisons. New evidence includes
88 complete abort records, 247 input observations, 32 rejected-load records and
sixteen actual descriptor-reuse rows with program IDs and stale-handle results.
Only descriptor numbers are normalized in complete owner prefixes; actual IDs
and descriptor reuse remain separate records.

The extractor checks active/pending holder bytes, complete owned/input bytes,
absent candidate ownership after discard, old admission/selection after reopening,
cleared unexecuted claims, fresh handles and selected registrations, one completion
per accepted operation, expected errors and unchanged source results. These are
finite executions. Descriptor closure establishes released ownership, not physical
JIT-page or storage reclamation; the existing
[destruction lesson](../../lessons/deferred-bpf-object-destruction.md) and
[active-helper prototype](../../../experiments/proto/archive/runtime/active-helper-close/README.md) explain that
distinction. Current map binding changes likewise do not erase an old active
holder, as observed by the
[running-record prototype](../../../experiments/proto/archive/runtime/migration-access-running-replacement/README.md).

## Admission and timings

The four-vCPU/1 GiB KVM guests reuse the existing Linux 7.1.8 #6 SMP PREEMPT
image in place, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Clang/LLVM 18.1.3 compiles fresh policy C through the retained project pipeline
from `rt-vm-registered-direct-20261013-02`; this does not claim the concurrently
changing current compiler. The selected prepared/native IR, both providers and
components, runtime executable sections, generated copies and BTF contracts
equal the preceding failed-load step. Canonical IR, BTF and images are reused
without copying. Manager verifier work stays 7,734; the 141-slot, three-function
source components take 1,572/1,573. Every limit remains 1,000,000. Rejected inputs
take zero/one work with the original `unknown opcode ff`/`R9 !read_ok` errors.

Medians over eight replacements:

| Operation | Separate native oracle | Compiled runtime |
|---|---:|---:|
| Combined initial/fresh preparation, load and selection | 85.279 ms | 91.853 ms |
| Prepared candidate discard | 71.292 us | 83.477 us |
| Old-entry reopen | 2.085 us | 10.963 us |
| Rejected load transport | 604.009 us | 501.967 us |
| Successful generated copy | 1.551 us | 6.366 us |
| Layout and entry publication | 1.831 us | 7.221 us |
| Detached retirement | 44.328 us | 14.205 us |
| Final closed interval through publication/retry | 640.629 us | 704.100 us |
| Ordinary source entry, 128 calls | 0.340 us | 1.190 us |

Combined preparation is the sum of the initial and fresh preparations, excluding
the intervening discard/reopen observations. The final closed interval starts
at the later reclose after migration cancellation, excluding the earlier held
abort/load interval. Publication ends before CSV output. Clock, management
transport and scheduling costs remain; compiled ordinary timing includes
`BPF_PROG_TEST_RUN`. These are observations, not a speed ranking, instruction
cost or latency bound. Unchanged admitted source code adds no per-call switching
lookup, scan or counter.

Native-kernel traces observe 3,945/4,076 original export calls during the new
native/compiled BusyBox workloads. Those are native Linux activity, separate
from FIFO calls through the private compiled component. Live Linux entry
replacement remains zero; the privately exercised BusyBox-path original count
stays three and RT gains no WK admissions. Complete real caller/type-user/object/
alias/producer closure, live routing, pointer payloads, source waits and
registration idioms, fixed bootstrap replacement and physical reclamation remain
open. WK alone owns whole-image runs; this step runs none.

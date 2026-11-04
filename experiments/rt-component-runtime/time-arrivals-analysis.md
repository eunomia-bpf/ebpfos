# BusyBox requests retained through time-component layout changes

Compiled C now retains eight actual BusyBox workload FIFO requests while the
time component's entries are closed. Each request relinquishes an unstarted
old-code reservation, survives cancellation, partial publication rollback and
layout migration, then selects new code and executes once. Separate native/eBPF
KVM runs match **160 original Linux calls and eight accepted/deferred/completed/
acknowledged requests** per guest. Four passing guests and 39 comparisons retain
the preceding layout behavior. Live Linux syscall replacement remains open.

## Workload input and compiled boundary

The [time-layout step](time-layout-analysis.md) already switches the admitted
Linux export `set_normalized_timespec64` between private 16/24-byte owned records
using generated migration and rollback. This step keeps that source, both
provider/component executable sections, source BTF contracts and generated
migration unchanged. The source remains a direct call; it performs no input
queue lookup or per-call switching accounting.

The byte-identical producer is a BusyBox shell script. Each of 128 iterations
mounts tmpfs, writes one to seven pages with `dd`, copies and compares the file,
reads its size with `wc`, emits `iteration pages` into the FIFO, waits for that
iteration in `/ack`, then unmounts. The test maps those scalar values to the same
time arguments as before: seconds `pages - 100`, nanoseconds from the retained
nine-case table indexed by iteration. This is a workload-derived private source
invocation, not interception of BusyBox's Linux syscalls.

[run_time.py](run_time.py) adds `--arrivals`, which includes the existing
`arrival.c`, `registered_arrival.c` and their writer helpers in the compiled
runtime closure. [entry_set_runtime.c](entry_set_runtime.c) connects their C
accept/begin/defer/complete APIs to the existing owner, registry and inventory.
Two fixed input records live in its stable state; this test uses record/entry 1.
The operation identity and two scalar arguments are accepted under the same
writer as publication. Registered begin atomically claims that exact acceptance,
selects the current typed registration and reserves pending execution, using one
ticket for both owners. Its selected metadata is returned only on success in the
invocation's private request. Failure preserves the selection output and input.

Deferral is allowed only before source execution. It clears the old claimant
and execution/version holder while preserving operation, acceptance and both
arguments. The caller relinquishes its old selected target/registration. These
layout-independent scalars have no old object, pointer or code reference and
may therefore survive the type epoch. Generated copies, journal rollback and
publication do not touch the waiting input. Completion after actual source
return consumes its bound claim and frame together; stale or duplicate commands
cannot replay source work. No source continuation, pointer-valued payload or
Linux queue discovery is supplied by this record.

C++ [time_arrival_control.h](time_arrival_control.h) prepares FIFO arguments and
observes the schedule. All input/entry transitions and layout/effect policy run
as compiled C in eBPF. Python builds, runs separate guests and extracts results.
The native oracle runs the same C policy through existing syscall adapters and
the exact original Linux normalizer selected from canonical native IR. No native
normalizer route is used by the compiled guest. No new KOperation, native-set
entry, kernel/verifier change or whole-image batch is involved.

## Calls arriving while entries are closed

In each of eight groups, the first fifteen FIFO requests execute normally. The
sixteenth is read but not executed or acknowledged. An actual old source entry
then holds on CPU `trial % 4`; after preparation closes admission, compiled C
accepts that already submitted BusyBox request in stable input storage. The
producer remains waiting for its acknowledgement throughout the switch.

Occupied acceptance refuses `EBUSY` without overwriting its arguments. Closed
registered dispatch returns `EAGAIN` without changing its input, execution slot
or private selection. Existing held source code blocks migration/retirement.
After actual return, the inherited inverse-refusal/reopen test executes old code.
The waiting request then obtains a real pending old-code reservation. That frame
blocks the complete layout scan, migration begin and old program release, even
though its source work has not started. Deferral releases that reference and
returns the same input to waiting; a duplicate deferral refuses `ESTALE`.

A fresh scan permits the existing migration schedule. While its writer is owned,
registered dispatch and reacceptance refuse without changing the input. The
complete record remains byte-identical across copying, cancellation, copied
partial publication failure, rollback, successful migration/publication and old
program close. Old work completed after cancellation is still migrated as in the
preceding step; the waiting input does not restore an earlier state snapshot.

Only after successful publication and old retirement does the same FIFO request
select the new registration. Its fresh ticket is later than the relinquished
one and names the new code and publication incarnation. The previous acceptance
cannot take a recycled record; the old claimant cannot finish the new reservation;
a second dispatch of claimed work refuses. The owner marks execution before
calling the original Linux member. Executing work cannot return to waiting.
Actual source return precedes bound completion, which clears the frame and marks
input done. Duplicate completion and dispatch of done input return `EALREADY`,
with unchanged input/frame and no source replay. Only then is `/ack` written.

Each final guest retains **215 input observations**, **111 full owner/object
observations**, 444 effect records and 320 execution observations. There are
160 source calls, 80 in each source version, including exactly one row for every
FIFO iteration 1–128. Precisely iterations 16,32,...,128 execute in the newly
published version; all other source cases keep the preceding values and versions.
The two entry slots execute 64/96 calls. Nine programs load, publish and close;
all eight copied cancellations, eight partial publication rollbacks, four
non-default reverse refusals and nine inverse refusals remain. There are **237**
expected refusals and zero unexpected failures. All eight accepted requests are
deferred, completed and acknowledged once. Final completed active value is
seconds **-99**, nanoseconds **999999999**, from FIFO iteration 128; removing
code preserves that latest completed request rather than the earlier migrated
value -3.

## Failure, correction and separate KVM evidence

Raw sources, compiler record, generated migration, objects, commands, verifier
logs, consoles and complete CSV histories stay compressed under:

- [rt-time-arrivals-20261013-01](../../results/rt-time-arrivals-20261013-01/):
  native guest completes all 160 source calls and eight accepted requests, but
  returns 12 with eight controller failures. The new pending-input deferral
  schedule already closes admission; the inherited layout schedule closes it
  again and expects zero. The runtime correctly returns `EALREADY`. The
  compiled guest is never launched, and the producer is stopped after the
  failed control verdict (`workload.rc=143`).
- [rt-time-arrivals-20261013-02](../../results/rt-time-arrivals-20261013-02/):
  removing only that redundant arrival-mode command repairs the controller.
  Native/eBPF guests both return zero, including the workload. All five
  runtime/provider/component executable sections are unchanged by the
  correction, and the complete 160-row native source stream matches the failed
  attempt. Removing a writer command changes generations and tokens, so the
  failure's input history comparison is explicitly projected: generation,
  acceptance/claim tickets, registration incarnations and positive token
  results are normalized; actual operation/arguments, errors, states, selected
  targets, values and multiplicity are retained. Fresh native/eBPF comparisons
  use complete streams.
- [rt-time-arrivals-layout-regression-20261013-01](../../results/rt-time-arrivals-layout-regression-20261013-01/):
  fresh native/eBPF preceding layout test without arrival mode. Both pass;
  seven full histories and all five executable sections remain identical to
  `rt-time-layout-20261013-04`, including its final -3/999999999 value.

The first host extraction stops because the failed attempt is not yet archived;
`retained_work_members` expects its compressed archive. Archiving and verifying
all **143** file contents repairs the extraction. The second draft wrongly keeps
positive result tokens in its failure-history projection; label and normalize
those changed tokens too. Both extraction diagnostics remain as
`extract-initial.log.gz` and `extract-projection.log.gz` in the passing root.
Neither changes execution or runtime policy. The failed expanded work is removed
only after this analysis/extracts are pushed; its compressed archive remains.
The existing [synthetic-entry lesson](../../archive/lessons/synthetic-entry-memory.md)
records the redundant-close expectation and exact comparison scope.

[extract_time_arrivals.py](extract_time_arrivals.py) emits fourteen adjacent
`time-arrivals-*.csv` tables, each below 1 MB. Its **39** comparisons comprise
nine complete fresh arrival streams, seven complete fresh/retained preceding
layout streams, five unchanged regression executables, four unchanged source
executables, five unchanged generated-source/migration/BTF contracts, one
byte-identical BusyBox producer, one complete keyed 160-call source comparison
with eight declared version changes, and seven failure-history/executable
comparisons. Complete owner prefixes include input records; only descriptor
numbers are normalized there. Actual program/map IDs remain separate evidence.
The extractor independently checks scalar bits, normalization, conserved input
bytes, old/new selections and tickets, exact source multiplicity, complete
migration bytes, rollback and final completed state. These are finite executions,
not a global scheduler/queue or all-interleaving proof.

## Admission and timings

All guests use four-vCPU/1 GiB KVM and the existing Linux 7.1.8 L1 image in place,
SHA256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Clang/LLVM 18.1.3 compiles fresh policy C through retained project LLVM passes.
Canonical IR, BTF and image are reused in place. The new owner takes **7,734**
verifier work against the unchanged **1,000,000** limit. The source components
retain **141 slots / three function records**, with verifier work **1,572/1,573**.
Each guest loads nine distinct program IDs and uses the same two actual owned
map IDs across its layout epochs.

Final medians over eight replacements:

| Operation | Native oracle | Compiled runtime |
|---|---:|---:|
| Preparation/loading/selection | 56.768 ms | 41.695 ms |
| Successful generated copy | 1.520 us | 6.501 us |
| Layout/entry publication | 1.750 us | 8.706 us |
| Detached retirement | 76.392 us | 95.667 us |
| Closed interval including failed publication/retry | 483.191 us | 726.081 us |
| Ordinary source entry, 128 calls | 0.341 us | 1.405 us |

Publication timing ends before CSV output. Copy/publication/retirement include
their management transport; the closed interval includes diagnostic retry and
observations. Native ordinary time measures its C wrapper and compiled time
includes `BPF_PROG_TEST_RUN`. Clock and scheduling cost remain. These figures
provide no speed ranking, isolated instruction cost or latency bound. Unchanged
source executable sections show that the added queue policy adds no lookup,
scan or switching counter inside the original source call.

Separate kernel traces observe **3,714/3,936** original export calls during
BusyBox work in native/compiled guests. Those remain native Linux activity;
private FIFO component execution does not replace those syscall paths. The
privately tested BusyBox-path source count stays three, live replacement stays
zero and WK admission counts do not change. Real caller/type-user/object/alias
and producer discovery, pointer payloads, source wait continuations and source
registration idiom ledgers, live Linux entry routing, fixed bootstrap replacement
and physical storage reclamation remain open.

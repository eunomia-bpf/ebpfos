# Registered inputs retain their object while component code is absent

Registered dispatch now runs together with owned-data acceptance, inspection and
removal for the original Linux `vm_stat_account` component. Separate native/eBPF
KVM completes 145 accepted inputs once, executes 338 original source calls,
loads/closes 17 programs and publishes 16 versions per guest. Eight periods with
no component code loaded retain waiting input and all completed accounting in
the same owned object. A final claimed client input retains data after its
actual source frame and every component program have ended.

The existing product C algorithms need no change. Their interface now documents
object-associated acceptance and independent client completion. The new C fixture
uses `storage_arrival_accept` and complete data scans with registered dispatch.
C++ prepares and observes actual programs/maps; Python runs and extracts.

## Lifecycle exercised

The selected function and original providers are the earlier admitted BusyBox
accounting component: exec, brk, mmap and unmapping call it in Linux. The full
private 1,216-byte `mm_struct` owns `total_vm`, `exec_vm`, `stack_vm` and `data_vm`.
The source has no callees, sleeping or source callback/timer registration. Two
optimized code versions have compatible BTF layouts. Source calls stay direct;
the registration ledger represents two runtime exports of one Linux function.

Each of eight trials retains the earlier actual held old source call, code
publication and registered pending-input checks. It then commits a retained
accounting update through original source and removes all component program and
bootstrap descriptors. The compiled runtime's independent map reference remains.

With entry absent/closed, object-bound acceptance conserves a new operation,
flags and page count. Registered dispatch returns EAGAIN without claiming it.
A zero data scan saved before acceptance refuses ESTALE; a fresh complete scan
finds that waiting input with zero execution holders and refuses destruction.
The actual object reference and completed source bytes remain intact.

Fresh compatible code loads over the same map. Partial absent-publication failure
rolls its registrations back while preserving input and data. Successful
activation publishes the new exports; fresh registered dispatch selects that
actual program and reserves one shared claimant/execution ticket. The original
source commits the accepted pages once, then bound completion finishes both
records. Reference rotation later preserves the same map while active code
holds another reference. All 128 BusyBox-generated requests also use object-bound
acceptance, registered selection and completion before acknowledgement.

Finally, a registered source entry commits one more page and actually returns.
Its execution holder ends, but its still-owned client input remains claimed.
All source programs then close. A complete data scan finds zero frames and one
claimed input, so destruction refuses. Independent client completion marks that
input done without replaying source. A duplicate completion invalidates a saved
zero scan; another fresh complete scan permits data removal. The old map ID can
no longer acquire a descriptor, and future object-bound acceptance returns
ENODEV without changing the ended input. These are distinct code, frame, input
and data lifetimes, in an explicitly associated private inventory.

## Runs and complete observations

Primary: `results/rt-registered-storage-20261013-02/`.
Both native and compiled controller/workload return zero. Per guest:

| Observation | Result |
|---|---:|
| Accepted / completed inputs | 145 / 145 |
| Original Linux calls / loads / closes / publications | 338 / 17 / 17 / 16 |
| Complete code removals/reactivations | 8 |
| Waiting-input / claimed-client destruction refusals | 8 / 1 |
| Stale data scan / absent dispatch / ended acceptance refusals | 9 / 8 / 1 |
| Independent storage acquisitions / releases | 9 / 9 |
| Unexpected failures / unowned map losses | 0 / 0 |

The 145 inputs comprise 128 workload requests, eight switch-time inputs, eight
accepted with no code and one final client operation. Sixteen partial registration
publications roll back, including eight absent activations. All 17 intentionally
invalid BTF loads refuse before ownership changes. Final original counters are
190/13/17/108, including every committed update before and during absent-code
periods. No pre-switch snapshot restores completed progress.

Regression: `results/rt-registered-storage-layout-20261013-01/`.
Separate native/eBPF guests pass 292 source calls, 11 loads/closes, ten publications
and ten registered inputs. Both generated allocator layout directions, copy
cancellation, partial registration rollback and unsupported inverse refusal pass.
The journal retains eight held aborts/publications and 64 competing refusals.
All 15 complete allocator streams remain byte-identical to
`results/rt-pcpu-registered-direct-20261013-01/`. Earlier accounting evidence at
`results/rt-vm-registered-direct-20261013-02/` also remains in the extraction.

[73 comparisons](registered-storage-differential.csv) include 58 complete
unprojected native/eBPF streams and 15 retained allocator comparisons.
[Results](registered-storage-results.csv),
[87 lifetime observations](registered-storage-stages.csv),
[128 workload inputs](registered-storage-workload.csv),
[switch-time inputs](registered-storage-inputs.csv),
[registered entries](registered-storage-entries.csv),
[owned source bytes](registered-storage-owned.csv),
[actual object/program metadata](registered-storage-metadata.csv) and
[source field offsets](registered-storage-layout.csv) retain key data.
All actual map IDs remain constant within each guest while storage is live;
numeric descriptors/IDs are separate observations, not a projected source-state
comparison. Both complete object contents match at every compared boundary.

Other extracts retain [cases](registered-storage-cases.csv),
[policy](registered-storage-policy.csv), [registrations](registered-storage-effects.csv),
[held calls](registered-storage-inflight.csv),
[allocator migrations](registered-storage-allocator-migrations.csv),
[allocator handoff](registered-storage-allocator-handoff.csv) and
[allocator journal](registered-storage-allocator-retention.csv).
Every CSV is below 1 MB; source-call totals come from actual before/after tags.

## Preparation recovery and report correction

Host attempt `results/rt-registered-storage-20261013-01/` stops before any guest:
shared cleanup removed `results/rt-packed-reorder-20261012-03/` and its outer
archive. [Attempt](registered-storage-attempts.csv) retains that raw error. Recent
published RT work archives still contain the identical compiler, selected
providers, original native objects, named bitcode and contracts. The runner now
reads only those small members, with explicit compiler/component run options.
The compiler record is unchanged, and both original provider objects match the
recent accounting/allocator archives byte-for-byte. No canonical input or image
is copied, and no whole-image run reconstructs the deleted pilot.

The first extraction wrongly expected an uninitialized observation descriptor
to retain its argument fields. The C fixture initializes acceptance/slot/kind
before invoking the product function; the closed boundary preserves its selected
target/incarnation outputs. The corrected extraction checks those supplied
arguments separately, along with unchanged input, execution and object bytes.
The complete native/eBPF stream comparison stays unprojected. Compressed
`report-error-01.log.gz` retains the failed report assertion; no guest rerun
was needed. Raw host work is archived only after analysis/extract publication.

## Admission, timing and remaining scope

The in-place L1 image remains Linux 7.1.8 #6 SMP PREEMPT, clang/LLD 18.1.3,
four CPUs / 1 GiB, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, at
`.build/p-native-source-prototypes-20261013/image`. The frozen project compiler
has seven lowering stages and 23 plugins. Configured headers and libbpf remain
in `.build/v-container-kernel-check-20261012` and are read in place.
[Context](registered-storage-context.csv), [admission](registered-storage-verifier.csv),
[programs](registered-storage-programs.csv) and
[provider comparison](registered-storage-providers.csv) retain identities.
Primary manager work is 7,405 instructions, source roots 371/359; the allocator
regression remains 11,668. Every work limit stays 1,000,000. No compiler pass,
kernel, native-set declaration, verifier rule/budget or KOperation changes.

[Primary native/compiled timing medians](registered-storage-timings.csv):
loading 6.727/2.450 ms; publication 0.260/1.505 us;
closed-to-publication 405.668/368.272 us; old retirement 80.061/84.757 us;
compatible absent activation 0.270/1.530 us.
[Ordinary intervals](registered-storage-ordinary.csv) are 41.531/43.866 us,
including acceptance, selection, completion, transport, full state reads and
reporting. Source instructions remain unchanged; these whole-entry intervals
neither isolate ordinary-call cost nor establish a latency bound.

[Filtered native traces](registered-storage-trace.csv) describe BusyBox's kernel
paths separately from the private compiled source executions. Map-ID removal is
a finite observed lifetime check, not general physical reclamation or producer
closure. Actual Linux object aliases, registrations/rearm producers, complete
context/layout-user discovery, live entry rebinding and all-eBPF boot remain
open. WK's completed line still lists 60/1,012 admitted BusyBox-path functions;
this step adds no original admission or measured live replacement. Raw outputs
stay compressed under the cited roots.

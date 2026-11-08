# Pending inputs protect the owned object's lifetime

Compiled data removal now checks accepted operations as well as execution
frames. A KVM control that releases the object reference with unread input loses
completed accounting even though every accepted operation eventually completes
once. The repaired separate native/eBPF pair matches **145 accepted/completed
operations, 338 Linux source calls, 17 loads and 16 publications**. Nine pending
input/completion controls keep the object alive with no component code or frames.
Both preceding modes pass. Live BusyBox-path replacement remains zero.

## Gap and product change

The [owned accounting component](owned-storage-analysis.md) retains one private,
full 1,216-byte `mm_struct` independently of its code. Its original Linux
`vm_stat_account` closure is admitted on WK's saved BusyBox paths. Code removal
can leave unread scalar requests in stable runtime records. A zero code drain
does not make those requests cease to need their data object.

New product C [`storage_arrivals.c`](../../runtime/link/compiled/storage_arrivals.c)
provides a complete data-user scan: all execution holders, regardless of version,
plus every associated accepted-operation record. Waiting and claimed records
block destruction; empty and completed records do not. Unknown states and
unfinished or changed scans refuse. The streaming scan has no new fixed capacity;
the fixture supplies two execution records and two accepted-operation records.

`storage_remove` checks absent/closed entries, the saved storage ownership
handle and a complete, fresh zero scan under the inventory writer, then closes
the object's reference. Object-bound acceptance uses that same writer: it checks
the live storage reference before conserving a request, and returns ENODEV after
destruction without changing the operation. The unchanged ordinary acceptance
transition is factored into a private shared C helper; existing interfaces retain
their behavior. All public functions fit BPF's five-argument calling convention.

Raw `storage_release` remains a descriptor operation with caller lifetime
obligations. It is still used for reference rotation while an active program
holds the same map. It is insufficient by itself to establish object destruction.
The new removal API supplies that policy for this complete, explicitly associated
object domain. External aliases, producers and membership remain the owner's
obligation. No typed pointer, layout fact or automatic discovery is granted.

## Counterexample and schedules

[Setup attempt 01](../../results/rt-data-arrivals-unsafe-20261013-01/) reaches
native KVM, accepts the first input, removes code and deliberately closes the
data reference. The observation controller then queries its cleared descriptor
as though still owned and exits 16; the compiled guest is not run. Excluding that
query from this destructive control repairs the diagnostic. This is a failed
setup, distinct from the source comparison below.

[Unsafe data-end control 02](../../results/rt-data-arrivals-unsafe-20261013-02/)
runs both separate guests. In every trial it retains an accepted request before
new-code loading, finishes the old source work, commits another accounting update,
then removes every component and bootstrap descriptor. The new passive scan
reports one pending operation and zero execution holders. The control ignores
that observation and uses raw reference release; all eight map IDs disappear.
Fresh compiled code receives a newly initialized object. Both the old accepted
input and another accepted input complete in that new object, and all 144
accepted operations complete once, but earlier completed state has disappeared.

All eight reloaded compiled observations have total/data counters 101/19.
Native totals are 102, 168, 241, 321, 394, 474, 561 and 648; native data counters
are 20, 86, 159, 239, 312, 392, 479 and 566.
[Counterexamples](data-arrivals-counterexamples.csv) retain every pair. Native
controller/workload return zero. The compiled controller returns 13 with 174
failed source/storage observations and its producer cleanup returns 143. These
are repeated consequences of lost state, not 174 different defects. The runner
reports failure; this is not a successful differential or verifier rejection.

[Repaired run 03](../../results/rt-data-arrivals-20261013-03/) uses checked
data removal. Its manager and component BPF objects are byte-identical to the
unsafe control; the lifecycle chooses the checked removal API. Its final
client-completion control is additionally described below.

An actual old source syscall remains active during independently loading the
replacement. The first accepted operation waits throughout loading, closed
entry and old-call drain. Replacement publication includes its existing partial
export rollback. After publication, a real retained accounting update completes;
all component code and bootstrap descriptors are then removed. No execution
frame remains, but the accepted input is still waiting. Checked data removal
returns EBUSY and preserves the complete storage reference and all source bytes.

A fresh compatible program reuses that same owned map. A second scalar input is
accepted while entry is absent. Partial absent-publication rollback restores the
export table and retains both inputs and completed data. Fresh preparation and
scan reactivate the program. Both queued operations then claim their saved
acceptance with a bound segment and complete once. Sixteen acknowledged BusyBox
requests per trial also use object-bound acceptance. Their scalar mapping flags
and page counts are conserved independently of code version; all these requests
commit writable-data accounting through the original source. Held old calls
still exercise execute, stack, data and ordinary mapping classes.

After the 128 ordinary requests, one final accepted operation runs its complete
source closure and releases its execution holder, leaving client completion
pending. All current component code is removed. The scan sees a claimed operation
with zero frames and again refuses destruction. Independent compiled completion
marks the operation done. A complete zero scan then refuses an obsolete ownership
handle; a refreshed scan is invalidated by a duplicate completion command and
refuses ESTALE. Only another fresh zero scan permits final data destruction.
Post-destruction acceptance returns ENODEV and preserves the old operation/slot.

| Repaired run 03, each guest | Result |
|---|---:|
| Accepted / completed operations | 145 / 145 |
| Source calls / completed observations | 338 / 169 |
| Program loads / publications / complete removals-reactivations | 17 / 16 / 8 |
| Complete arrival / owned-storage / data-scan observations | 765 / 59 / 12 |
| Policy / effect / actual in-flight observations | 73 / 66 / 24 |
| Waiting-input / claimed-completion destruction refusals with no frames | 8 / 1 |
| Stale data scan / stale ownership / post-destruction input refusals | 1 / 1 / 1 |
| Delayed entries / delayed completions preserving reused records | 143 / 285 |
| Occupied or duplicate operations refused | 434 |
| Replacement and absent-publication rollbacks | 16 |
| Storage acquisitions / releases / numeric storage FD reuses | 9 / 9 / 8 |
| Removed journals / closed program descriptors / failures | 17 / 17 / 0 |

Final native/eBPF total/data counters are 727/645, with execute/stack 13/17.
[Results](data-arrivals-results.csv), [source states](data-arrivals-cases.csv),
[complete accepted records](data-arrivals-arrivals.csv), [complete objects](data-arrivals-storage.csv),
[destruction scans](data-arrivals-data-scan.csv), [policy](data-arrivals-policy.csv),
[complete journals](data-arrivals-effects.csv) and [actual in-flight calls](data-arrivals-inflight.csv)
retain the small data. Successful streams match byte for byte between guests.
Extraction checks independent expected inputs and one acceptance/completion per
operation, pending-only zero-frame scans, every post-drain object byte through
reload/rollback/reactivation, and one unchanged map ID per successful guest.
[Metadata](data-arrivals-metadata.csv) keeps actual IDs/descriptors separate.

## Admission, measurement and previous modes

All runs read the same existing L1 image in place: Linux 7.1.8 / Clang-LLD 18.1.3,
SHA256 `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`,
four CPUs/1 GB. The earlier retained runtime compiler stages and original
accounting providers are restored; [context](data-arrivals-context.csv) records
the actual identities. This is the earlier RT image, not the newest native-set
registration image. Native runs first and compiled runs separately. Native uses
the same policies with native syscall adapters and original x86 Linux bodies;
compiled source has no native fallback. C++ remains ELF/BTF/map preparation and
observation, and Python remains orchestration/reports. No canonical IR, BTF or
image copy; all raw inputs, output and build work remain compressed.

[Verifier data](data-arrivals-verifier.csv): new manager 6,969 processed
instructions, source entry graphs 115/103, with unchanged 1,000,000 limits. The
three-function entries retain 111/114 slots and 558/569 JIT bytes; both Linux
provider bodies are unchanged. [Every load](data-arrivals-programs.csv) remains.

[Allocator-arrival regression](../../results/rt-data-arrivals-allocator-regression-20261013-01/)
matches 144 accepted/completed inputs, 304 source calls, nine loads and eight
32/40-byte layout publications, including generated migration, cancellation and
rollback. Complete source/policy/in-flight/journal/migration/arrival streams also
match its preceding pushed `rt-loaded-arrivals-20261013-01` run exactly.
[Storage-only accounting regression](../../results/rt-data-arrivals-storage-regression-20261013-01/)
matches 17 loads, 16 publications and 304 source calls. Complete source, policy,
in-flight, journal, storage and held-object streams also match the preceding
`rt-owned-storage-20261013-03` run exactly. No new regression admission is claimed.

[Native/compiled medians](data-arrivals-measurements.csv): the controlled ordinary
replacement closed-entry window is 434.190/220.725 µs. The complete code-absent
window is 2.154/0.913 ms, including bootstrap preparation, refused destruction,
the second input, partial publication rollback, fresh scan and observations.
Repaired activation alone is 22.185/1.561 µs through its invocation interface.
These eight-sample management timings do not isolate patching or establish a
causal speed advantage. [All samples](data-arrivals-timings.csv) remain.

Accepted ordinary-entry medians are 65.855/51.967 µs, including acceptance,
duplicate and delayed-command controls, multiple manager invocations, source
calls, complete record observations and CSV writes. No switching lookup or
counter is added inside the original Linux body, but zero total overhead remains
unestablished. Data scans/removal occur only on the management path.

[Filtered kernel traces](data-arrivals-trace.csv) retain 9,348/9,872 actual native
`vm_stat_account` calls without recorded trace loss; the `busybox` task accounts
for 9,278/9,798. These establish path relevance, separately from the 338 private
source calls. Successful controllers and acknowledged workloads finish with zero.

The domain has one private object, two supplied operation records and complete
supplied entry membership; unused MM fields stay initialized. This establishes
neither general object/alias/producer discovery nor actual process-mm lifetime,
source waits or callbacks. The helper itself registers no callbacks/timers/work;
the ledger describes two runtime exports. Independent cross-program direct-call
patching, compiled ELF/BTF preparation after handoff, real caller/context closure
and live BusyBox binding remain open. Map-ID disappearance is a bounded eventual
observation, not a physical reclamation bound. Finite schedules are no general
proof. No new KOperation, native-set entry, kernel or verifier change, or
whole-image batch; no live BusyBox replacement percentage is gained.

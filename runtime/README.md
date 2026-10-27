# Component runtime algorithms

The current source groups follow the staged code map in [the design](../docs/design.md#current-staged-plan-supplement-2026-10-25).

| Directory | Code |
|---|---|
| `link/` | Pipeline, admission, compatibility, source preparation, link units and transactions; shared host controllers, headers and compiled runtime support. |
| `process/` | Task and object bindings, file trials and scheduler-policy controls. |
| `native/` | Native source builds, ABI/import handling, entry preparation and journal controls. |
| `measure/` | Workload measurement, timing and result readers. |
| `tests/` | Runtime and guest controls and test support. |

Guest transport is shared in [tools/kvm_guest/__init__.py](../tools/kvm_guest/__init__.py), and the command remains `python3 tools/rt.py`.

The object interface is `runtime.link.api.Session` and
`python3 tools/rt.py session --plan PLAN --sdk SDK --libbpf LIBBPF --image IMAGE --work WORK --out OUT`.
A session links source-checked native or verified versions, selects the view
inherited by subsequent workloads, runs workloads, unlinks a view and reads its
status. Experiments call the same library as the command:

```python
from runtime.link.api import Session

session = Session().baseline("method", "original.bc")
session.link("version", [{"function": "method", "replacement": "new_method",
                          "source": "changed.bc"}], backend="native")
session.select("version").execute(["/workload"])
session.unlink("version").status("version")
session.write("plan.json")
```

`backend="verified"` supplies `object` and `compiled_function` in place of
`replacement`. Native bodies are counted staged exceptions; source effects,
shared-state compatibility and BTF/ABI checks apply through the shared runner.
Selection controls future object creation. Unlink clears that selection and
closes the controller's lease; already-created objects retain their tables and
code until their callbacks finish. Automatic creation hooks cover file
operations, inode operations and socket protocol operations. Inode and socket links supply
`binding_ir=Path("original-image.bc")` to `Session.run`, or
`--binding-ir original-image.bc` to the command. This is the complete configured
Linux image IR before the binding hooks; the linker analyzes table address
uses and leaves refused tables global. Source-to-image correspondence remains
a trusted build input. The socket hook runs after protocol creation, shares the
listener's table lease with accepted sockets, and releases it at final inode
free. Kernel-created sockets stay global. [Socket KVM steps and CSVs](../experiments/rt-linking/sockets-20261026/analysis.md)
cover Unix stream, datagram and sequenced-packet tables plus netlink in the
test configuration. Other protocols and later changes to socket operations
remain unmeasured.

[Descriptor-transfer KVM steps and CSVs](../experiments/rt-linking/socket-transfer-20261026/analysis.md)
exercise `SCM_RIGHTS` between independent tasks, creator exit, retained socket
bindings after unlink, explicit revocation and final code release. The receiving
task's newly created sockets keep the global binding. These tests use the same
`Session` library and `tools/rt.py session` command.

[Queued socket-rights KVM steps and CSVs](../experiments/rt-linking/socket-queue-20261026/analysis.md)
keep unread `SCM_RIGHTS` messages as the owners of bound socket files after
creator exit and view unlink. Peeking and closing the resulting descriptors
leaves the original rights queued. Consuming, truncating or discarding the
messages releases code after the remaining file references close. Global
receivers remain alive through module removal. The same library and command
run all three cases against separate native boots.

[Mixed inode/socket exec steps and CSVs](../experiments/rt-linking/object-exec-20261026/analysis.md)
bind both kinds in one view and one module. Descriptors retain their objects
and methods across exec after the task clears its future-object selection;
descriptors marked `FD_CLOEXEC` close and fresh objects use global methods.
Revocation restores one view while another remains bound. Closing either
resource class first retains code for the other, and final object release
allows module removal while the workload tasks remain alive. These are
unchanged-source native diagnostics through the same library and command.

[Combined object and scheduler KVM steps and CSVs](../experiments/rt-linking/object-scheduler-20261026/analysis.md)
keep inode/socket objects alive across exec while deadline, real-time and fair
class journals remain selected in the same Session. Separate rounds retire
scheduler code before object code and object code before scheduler code.
Revocation, retained asynchronous object work and class restoration use the
same library and command. Scheduler selection still applies to every user of
the shared class; it does not make a private scheduler for each object.

Admitted image tables are allocated and BTF-checked at link time, before
selection. Inodes reserve their creation view during allocation and resolve
its table at the first dentry publication under the inode lock. Their code
reference survives synchronous filesystem destruction and RCU readers through
an independent retirement record. Existing shared inodes keep their original
binding. [Inode KVM steps and CSVs](../experiments/rt-linking/inodes-20261026/analysis.md)
exercise Linux anonymous inodes, descriptor sharing and a held RCU reader.
The unchanged-source versions with an opaque prototype use the existing
`differential_effects=True` option or `--differential-effects`; the comparison
grants no access to opaque storage. [Ramfs KVM steps and CSVs](../experiments/rt-linking/ramfs-20261026/analysis.md)
exercise unmodified `simple_setattr` and `simple_getattr` on regular files,
including data truncation, hard links, renamed paths and cached inodes after
the creator exits. Two views coexist; revocation restores one while the other
keeps its binding, and final alias removal or unmount releases code. Other
filesystems and later changes to inode operations remain unmeasured.

[Unnamed-inode KVM steps and CSVs](../experiments/rt-linking/inode-tmpfile-20261026/analysis.md)
exercise ramfs `O_TMPFILE` creation in two views, descriptor transfer to a
global receiver, and later `linkat` publication after creator exit and view
unlink or revocation. Adding a name and reopening it preserve the inode
binding. Exclusive temporary files remain unnamed, and a final cached name
retains code after all descriptors close. Both public interfaces use the
existing creation hooks and unchanged-source native versions.

[Tracefs directory steps and CSVs](../experiments/rt-linking/table-calls-20261027/analysis.md)
exercise directory creation, cross-view access, revocation and cached code
ownership through the same library and command. The operations-table reader
follows arguments into defined local helpers; unknown calls, returned table
addresses and identity-sensitive uses remain refused. That step raised copy eligibility
from 31 to 33 tables out of 53. The instance-parent table is
prepared but already exists before task selection; its methods stay global.
New trace instances exercise the ordinary directory table. The versions are
unchanged-source native staged exceptions, with no new eBPF admission.

[Procfs constant-record steps and CSVs](../experiments/rt-linking/table-records-20261027/analysis.md)
exercise eight more inode tables through both interfaces. The reader follows
immutable local record initializers by byte offset, including arrays and
known callback forwarding. Record casts cannot hide a table-pointer read;
unknown consumers and callbacks, representation reads and mutable or visible
record initializers remain refused. Copy eligibility is 41 of 53 configured
tables. The diagnostic creates procfs objects in two views, clears task
selection, and checks worker calls after unlink and revocation. Cached procfs
inodes retain code after the descriptors close; creator exit permits removal.
These are unchanged-source native staged exceptions.

Scheduler-class tables remain at their original addresses because Linux uses
their identity and address order. For an immutable shared table, pass
`shared_object="stop_sched_class"` to `Session.link` (the same field in a
command plan). `select(name)` switches the method entry for every user of that
class; `unlink(name)` restores it and retires its code through the existing
journal. This selection does not create a private task class. `select()` with
no name still clears only the future-object selection.

Shared binding requires `binding_ir`, `binding_optimized_ir` and `binding_elf`
in `Session.run`, or `--binding-ir`, `--binding-optimized-ir` and `--binding-elf`
in the command. Use `differential_effects=True` or `--differential-effects`
for the complete-unit source comparison. The compiler checks that each method belongs exclusively to
that immutable table in the complete supplied source and optimized image.
A direct caller is allowed when its entire incoming graph closes on that same
owner in both IRs and the native image. Stock GNU objdump supplies decoded
native calls and branches; a materialized native entry address prevents binding.
ELF function extents and Linux alternative records identify their owners.
Unclassified auxiliary text cannot justify a new direct-call allowance;
previous IR-only eligibility remains unless the native scan contradicts it.
Inline copies, native aliases, external entries and other owners still refuse.
These remain trusted corresponding build inputs. Current shared bindings accept native
versions from the same complete source unit only; changed versions need a
shared-state compatibility proof. Each named binding owns an independent
journal, with several methods allowed in the same binding unit. An unlink may
request `retirement_wait_ms=10000` in the library or command plan. This repeats
the full cold retirement audit after `EBUSY` while the requested interval
remains; an in-progress audit may run longer. A detected old frame and unsupported audits still refuse immediately. The
default is one attempt, and replies report the audit attempt count and failing
unlink stage. Journals for
distinct entries may remain selected together; selecting or unlinking one
leaves the others alone. The kernel retains its existing rejection of
conflicting activation, including stock ftrace conflicts. The runner sizes its
request from the largest journal batch across the session and follow-up plans;
the BPF manager and host controller use the same layout. [Batch KVM steps and
CSVs](../experiments/rt-linking/scheduler-batch-20261026/analysis.md) cover three
methods of the stop class, restoration, retirement and failed preparation.
[Nonconstant scheduler steps and CSVs](../experiments/rt-linking/scheduler-table-abi-20261026/analysis.md)
cover four unmodified stop-class methods that read real runqueue/task state
and update `exec_start`. The native builder can prepare private callbacks
through their immutable table when the final image retains their complete C
ABI and original argument positions. This supplies no shared-state compatibility
proof for changed algorithms.
[Scheduler global-data steps and CSVs](../experiments/rt-linking/scheduler-imports-20261026/analysis.md)
cover RT and fair interval methods, original scalar storage imports, policy
changes and sequential journal retirement with module unload/reload. The
source builder keeps non-owning data declarations as ordinary imports and
omits identical extra exports already present in Kbuild's symbol file.
[Scheduler KVM steps and CSVs](../experiments/rt-linking/scheduler-20261026/analysis.md)
record the measured method, identity/order, rollback and code lifetime.
[Private native-import steps and CSVs](../experiments/rt-linking/scheduler-private-imports-20261026/analysis.md)
cover a nine-method source class calling eight original private functions.
Imports check the final C ABI and source types without reserving a callee's
entry for patching. Immutable method fields retain their ABI when LLVM keeps
an exported alias name. These checks do not grant exclusive table ownership.
Session guest RAM is configurable with `memory_mib` in the library and
`--memory-mib` in the command; complete source contracts can exceed 512 MiB.
The guest watchdog, including result export, is configurable with
`timeout_seconds` and `--timeout-seconds`.
[Combined scheduler session and CSVs](../experiments/rt-linking/scheduler-alias-plan-20261026/analysis.md)
use one 21-method generation across deadline, RT and fair class journals.
The import planner follows existing exported aliases by their original C
declarations and retains exact compressed inputs for replay after SDK builds.
[Public-data preparation and CSVs](../experiments/rt-linking/scheduler-public-data-20261026/analysis.md)
build a 28-method generation using original public record and per-CPU storage.
`tools/rt.py plan-native-imports --public-data-ir image.bc` supplies the original
image's public data definitions; each `--original-ir` still supplies its own
configured object for private callee lookup. Source selection follows existing
import aliases when their old names disappear from the archive. A fair-class
version checks accounting against original runqueues on all four guest CPUs
through both public interfaces.
Existing exported public data can also appear as definitions after source IR
is linked. The native planner carries these as ordinary_definitions; native
preparation compares their full C type and physical storage with the actual
image, then removes their source initializer before optimization. Mutable
state stays live in the original object; read-only values must match. Private
aliases retain their narrower rules. [Steps and CSVs](../experiments/rt-linking/public-definitions-20261027/analysis.md).

[Pidfd inode and public-data steps and CSVs](../experiments/rt-linking/pidfs-data-20261027/analysis.md)
exercise two unchanged-source pidfs getattr generations and their ordinary
anon-inode callees. A duplicate and a second pidfd_open after clearing selection
retain the existing inode binding. Worker calls survive view unlink; revocation
restores the other inode. Closing the pidfds releases code while both creators
and children remain alive. Two native mapping-helper generations also use the
original exported sentinel objects, whose reference counts remain unchanged.
Both public interfaces match separate native boots.

[CPU-hotplug steps and CSVs](../experiments/rt-linking/scheduler-hotplug-20261027/analysis.md)
exercise two unchanged-source generations of the deadline and RT runqueue
online/offline methods through the same library and command. Real CPU
transitions and ordinary/FIFO child checks match separate native boots;
stock kprobes observe the kernel-thread calls. All five class tables retain
their bytes, addresses and order through both selections and restorations.
The native module keeps its ordinary SMP lock records and original helpers.

[Exported assembly imports and CSVs](../experiments/rt-linking/scheduler-assembly-20261026/analysis.md)
retain native inline assembly and its original constraints when an external
symbol names a function already defined and exported by the image. The ordinary
module linker resolves that reference; the planner records it separately as
`assembly_functions`, without claiming a C prototype or eBPF admission.
Fixed emitting section/alignment/record directives use LLVM MC and ordinary
native module relocation; every undefined symbol still needs an existing
exported ELF function. Conditional directives, macros, source inclusion and
symbol assignment remain refused. Symbolic operands and raw data references retain their
existing refusals. The fork-method workload uses the same `Session` library
and `tools/rt.py session` command, with stock kprobes for diagnostic execution
counts; it makes no timing claim.
[Original-callee closure and CSVs](../experiments/rt-linking/scheduler-callees-20261026/analysis.md)
complete the prepared scheduler group using two original private function
aliases and one ordinary function export. The diagnostic runner's `--complete`
mode uses sequential deadline, RT and fair class journals through the same
library or command. Multi-CPU task masks exercise the real class selection
methods; stock probes distinguish the active class from restored classes.
Private task classes, changed scheduler algorithms and whole-image F2 remain
pending.

[Complete scheduler group and CSVs](../experiments/rt-linking/scheduler-group-20261026/analysis.md)
exercise the prepared methods through overlapping deadline, RT, fair, idle
and stop journals, with reverse restoration and an inactive overlap control.
The same library and command retain complete source contracts as JSON text,
decoding one resident at comparison time. Registry format 2 validates every
encoded contract on load; the reader also accepts format 1. Older controllers
reject the new format. Saves stream the contracts, and unchanged state is not
serialized again. This changes controller memory and file operations without
adding instructions to replacement bodies.


[Scheduler lifecycle steps and CSVs](../experiments/rt-linking/scheduler-lifecycle-20261026/analysis.md)
extend observation to marked whole-guest windows for callbacks running in
idle tasks and kernel threads. The same named class journals survive CPU
offline/online, task exits and voluntary yields. Native source bodies and
the public library/command are unchanged; the old process-only probe mode
retains its separate regression. These diagnostic counts carry no timing
or per-process attribution claim.


The shared entry point is `python3 tools/rt.py`: [source compilation andnamed linking](SOURCE.md), then [matched workload measurement](MEASUREMENT.md). Measurement uses the same public named controller andprepared objects;the client,builder,reader andfixed four-arm runner live here. The sections below retain the separately scoped compiled-runtime algorithms andtheir evidence.

`link/compiled/link.c` is the first product runtime policy compiled by the
project's LLVM pipeline into admitted eBPF. It scans publication-time export
metadata by symbol, BTF prototype and interface layout versions, refuses
incomplete scans, missing/ambiguous exports and incompatible layouts, and
selects an opaque code handle. It uses no native service or ordinary-call
lookup. [KVM analysis/CSV](../experiments/rt-component-runtime/link-analysis.md)
records the incomplete-scan counterexample and its correction. At that first measurement, loading, code-reference lifetime, direct-call
publication and quiescence remained unimplemented; subsequent steps below
add these separately scoped mechanisms.
The [next loading measurement](../experiments/rt-component-runtime/loaded-analysis.md)
connects that policy to actual resident min/max exports in one multi-entry
object. Its C++ controller is bootstrap/test code, not an OS runtime.
The [direct-call publication measurement](../experiments/rt-component-runtime/direct-analysis.md)
then separately compiles a caller object, checks its actual imports and
statically links complete callee bodies using ordinary libbpf. The resulting
closures use direct BPF calls and pass the separate-native KVM differential.
This advances bootstrap preparation; it supplies no independently loaded
JIT call target, after-handoff compiled loader or concurrent update.

`link/compiled/drain.c` is the next admitted cold runtime part. It examines
execution-holder records one at a time, retaining suspended returns and
pending entries as blockers independently of CPU idleness. Incomplete or
changed inventories refuse. [KVM analysis/CSVs](../experiments/rt-component-runtime/drain-analysis.md)
record explicit policy inputs plus original Linux state updates. Entry and
scheduling code must still produce the complete records and exclude their
mutation through publication; the scan does not grant publication or supply
that missing compiled integration. Ordinary component calls do not use it.

`link/compiled/execution.c` produces those records at segment boundaries and
retains a unique incarnation until completion. Odd inventory generations
expose a writer in progress; ordered completion publishes its record stores.
Scalar return values avoid output-pointer aliases with that writer state.
[KVM analysis/CSVs](../experiments/rt-component-runtime/boundary-analysis.md)
exercise three held compiled task entries, real source updates, drain after
return and stale completion refusal. This still needs compiled hardware and
scheduling integration, stable complete inventories, entry closure and code
references; it supplies neither all-context discovery nor code replacement.

`begin_bound`, `close` and `reopen` in that compiled producer now select the
binding and reserve pending entries under one writer, exclude new entries
while existing calls finish, and abort closure without restoring old state.
The scanner recognizes the all-zero never-used slot while still refusing
unknown live holders. [KVM analysis/CSVs](../experiments/rt-component-runtime/admission-analysis.md)
cover an actual delayed entry prelude, two held source-call segments, 520
closed-entry refusals and post-drain retry. Complete scheduling/entry
integration, executable references and second-version publication remain open.

`execution_publish` now publishes a prepared entry graph under the inventory
writer after checking completed selection, closed admission and a complete
unchanged zero drain. It preserves the post-drain state and releases admission
with the new binding. [KVM analysis/CSVs](../experiments/rt-component-runtime/switch-analysis.md)
exercise eight publications between real resident min/max compilations,
in-flight old callers, stale-snapshot refusal and new calls on the same objects.
Provider/caller links are prepared with the existing typed static ELF linker;
ordinary source calls stay direct. The owner supplies admitted graph references
and complete inventory membership. This supplies entry-graph publication,
with independent instruction patches, after-handoff loading, full-context
integration and old-text retirement still open.

`link/compiled/effects.c` journals stable export-registration cells with ordered
abort inverses and per-version ownership. `execution_effects.c` applies,
reverses, publishes and unregisters them under the entry inventory writer
after a fresh closed drain. Abort preserves completed source work; removal
does not resurrect a predecessor or clear a successor's registrations.
[KVM analysis/CSVs](../experiments/rt-component-runtime/effects-analysis.md)
exercise both real min/max exports, partial reversal and current/superseded
removal. This covers runtime export publication; source callback/timer/work
register/unregister idioms and code reclamation remain open. Targets require
owner-supplied admitted executable references and complete typed target sets.

`link/compiled/migration.c` reserves the same closed, drained inventory writer
through an object migration cursor, refuses incomplete publication, and uses
the export journal for joint code/type publication or rollback. Begin returns
a scalar token; active source state is never restored from an old snapshot.
[KVM analysis/CSVs](../experiments/rt-component-runtime/layout-analysis.md)
exercise three current min/max objects across a BTF-generated 24→32-byte
layout change and checked reverse, partial copy/publication failure, and one
compiled driver for successful and failing publication. The owner supplies
complete objects/users, disjoint inactive storage and admitted migrators.
General alias rebasing, all-context integration and reclamation remain open.

Cancellation uses the journal retained in the migration domain. Begin copies
immutable preparation while reserving the closed, drained writer; abort and
publication take no external journal or selection. Cancellation reverses
applied export changes before releasing the writer; an unavailable inverse keeps
both exclusion and admission closed for repair/retry. The compiled driver also
cancels its candidate after publication validation failure. The
[cancellation differential](../experiments/rt-component-runtime/cancellation-analysis.md)
records the previous unsafe reopening, eight repaired cancellations, eight
inverse refusals and eight subsequent publications in separate KVM guests.

The [prefix-layout differential](../experiments/rt-component-runtime/prefix-analysis.md)
uses the same compiled protocol when all retained sample addresses move eight
bytes. C++ BTF/source relayout maps the original functions' 37 accesses, callers
rebuild their array layout, and typed migration transfers current fields before
joint publication. A separate native reference runs the unmodified Linux
algorithm. Both migration/reversal and cancellation match; reference rebasing
and arbitrary layout-user discovery remain outside this private domain.

`ebpfos_runtime.c` and `link/include/ebpfos_runtime.h` retain a host model of
component admission, epoch publication, state migration and rollback.
`ebpfos_control.c` is the generic control ioctl adapter. These are reference
implementations; the end-state runtime must itself compile to verified eBPF
with KOperations. Host tests do not establish that milestone.

Native function routes, caller marshalling, native imports, takeover and
arena compatibility pipelines were removed on 2026-10-06. Their reports are
in [history](../docs/history/runtime-before-end-state/README.md).

Run `tests/component-runtime/check.sh` for the transaction model and
`make component-closure-entrypoints-check` for component ELF/call linking.
The architecture and current oracle are [design](../docs/design.md) and
[implementation](../docs/implementation.md).


The [packed-sample differential](../experiments/rt-component-runtime/packed-analysis.md)
uses this compiled protocol when the timestamp and value swap inside each sample.
Source relayout rebuilds all affected formals/locals and converts wide register
representations while preserving every source memory width. BTF-derived typed
migration transfers named fields; native Linux's unmodified algorithm supplies
the independent reference. Publication, inverse refusal and cancellation pass,
with both earlier layouts retained as regressions. General reference rebasing,
allocation relayout and executable-reference retirement remain open.

The [journal ownership differential](../experiments/rt-component-runtime/owned-journal-analysis.md)
records a cancellation that previously accepted an unrelated prepared journal
and reopened a partially rebound graph. The domain now retains its selected
version, copy count and journal under the same writer reservation. Preparing
another journal cannot redirect cancellation. The owner archives the finished
journal with its version before starting another migration; object/reference
discovery and retirement remain open.

The [migration-runtime handover differential](../experiments/rt-component-runtime/handover-analysis.md)
replaces the compiled migration engine, generated migrators and their caller
while preserving its live cursor, journal and three min/max objects. Independent
compiled execution/drain/link code closes runtime admission. Held calls and
explicit saved continuations retain the old graph until completion or abort;
continuations finish while admission is closed. Scalar operation/disposition
interfaces keep the handover entry independent of the engine's owned layout.
Eight resident-graph publications and 104 source calls match separate native
KVM. This replaces the migration portion of the runtime with unchanged runtime
layouts; replacing the remaining runtime or reclaiming code stays open.

The [min/max sample-growth differential](../experiments/rt-component-runtime/growth-analysis.md)
uses the same compiled migration transaction for unequal sample extents and
array strides. The source compiler grows both local sample constructions and
lifetimes before admission; generated typed migration transfers retained fields
and zeroes destination padding. Complete storage and cancellation histories
compare against separate native KVM. General object/reference discovery remains
outside this private domain.

[Migration command ownership](../experiments/rt-component-runtime/tokens-analysis.md)
checks the caller's saved begin token on cancellation and publication, as on
advance. A delayed command from an earlier use of the same domain cannot cancel
or publish its newer transaction. Cancellation takes five BPF arguments and
publication four; both refuse a mismatch before changing the journal, bindings
or writer. The compiled runtime caller retains its token across a held frame.
Separate KVM reproduces the previous acceptance and verifies unchanged storage
on stale refusal, matching-token progress, rollback and runtime handover.

[Registration reuse](../experiments/rt-component-runtime/registrations-analysis.md)
separates a compiled version from each publication of its exports. Cells,
published ledgers and entry bindings retain the positive token of their owning
writer as their registration incarnation. Replacing and republishing the same
code cannot make a delayed old removal own the fresh cells or entry binding.
Partial rollback compares and restores the complete owner/target/incarnation;
current removal clears only its matching publication and keeps admission closed.
The existing writer refuses generation overflow, so this adds no counter to
ordinary Linux calls. All affected runtime layouts and callers compile together.

[Reactivation after removal](../experiments/rt-component-runtime/reactivation-analysis.md)
uses an explicit absent-domain drain: there is no retiring code version, so
any executing, saved or pending record blocks activation. Ordinary drain still
requires a nonzero retiring version. Closed admission, complete inspection and
an unchanged inventory are checked under the publication writer. Typed entries
can then publish again with a fresh registration identity while their compatible
owned data stays intact. Partial entry publication reverses to the absent state.
This does not discover object/reference holders or migrate an incompatible layout.

`link/compiled/arrival.c` retains a not-yet-entered operation's two scalar argument
values in stable owner-supplied storage. Acceptance, claim and completion share
the publication inventory writer. Occupied records refuse replacement; each
acceptance and claimant has a distinct writer token, so delayed completion
cannot consume a recycled operation. Claimed operations retain their owner
until completion, and completed records can accept a new operation. This adds
no operation to an ordinary source call. The owner supplies the operation's
meaning, argument types, storage lifetime, entry permission and execution frame;
these scalar records grant no pointer authority and are not saved continuations.
[Accounting arrivals/CSVs](../experiments/rt-component-runtime/vm-arrivals-analysis.md)
match separate native/eBPF KVM across publication rollback, new-version
execution and delayed completion while a new source segment is held.

`arrival_begin_bound` now binds dispatch to the acceptance saved by that
operation's owner. Under one inventory writer it checks the acceptance and
waiting state, reserves the bound pending segment, and records its claimant.
Failure changes neither operation nor execution slot. The caller retains the
returned claimant and reads its protected slot incarnation for later segment
transitions. Ordinary entry reservation shares the same private reservation
helper. [Dispatch ownership/CSVs](../experiments/rt-component-runtime/vm-dispatch-analysis.md)
reproduce an index-only delayed dispatch claiming a recycled operation in
both KVM guests, then verify seven stale refusals and the default arrival
regression. Code/context/storage association remains the entry owner's duty;
this is not general scheduler or executable-reference integration.

`link/compiled/load.c` submits a prepared component image to the stock
`bpf_sys_bpf` helper and closes owned descriptors through `bpf_sys_close`.
The caller retains the instruction/function buffers and BTF reference through
load, supplies effective flags, and owns any optional userspace verifier-log
buffer. A log address is passed as a scalar because the stock verifier keeps
that address in userspace even when load attributes are in kernel memory.
[Loading analysis/CSVs](../experiments/rt-component-runtime/load-analysis.md)
record eight independently loaded allocator programs, 128 source calls matching
separate native KVM, invalid BTF/log refusal and checked descriptor release.
This primitive does not drain users or publish code. Complete ELF/BTF
preparation after handoff, concurrent publication with executable references,
cross-program direct calls and live BusyBox routing remain open.

`link/compiled/program.c` retains each loaded descriptor under a distinct load handle.
Only that prepared reference can be published through the execution writer.
Detached published references require a complete fresh zero scan of their own
handle before descriptor release; a current bound reference refuses release.
Closed, drained removal clears the current entry and closes its descriptor in
one writer. Delayed management commands retain the handle, so descriptor reuse
cannot make them own another program. A single cold owner serializes these
operations and supplies complete membership and external-producer closure.
[Reference analysis/CSVs](../experiments/rt-component-runtime/reference-analysis.md)
exercise actual old BPF syscalls during new-code loading, shared private allocator
state, publication refusal/retry, retirement with a new pending entry and final
removal. These operations add no instrumentation to ordinary source calls.
Physical reclamation, complete discovery, independent direct-call patching,
layout-migration integration and live BusyBox routing remain open.

`link/compiled/program_effects.c` couples a loaded reference to its registration
journal. Publication checks the selected loaded handle and applies its effects
under the existing quiescence writer; partial failure reverses them and retains
the prepared descriptor. Detached retirement removes only that publication's
registrations before closing its program, preserving successor registrations.
Current removal keeps entry closed while checking inverses and closing the
descriptor. A failed inverse retains the reference and binding; a failed close
retains the journal's actual removed state for retry without duplicate inverses.
The sole cold owner serializes this state and supplies complete typed registry
membership and all executable/producer holders. No ordinary source call reads
the journal. Instruction and function-description buffers use their concrete
Linux UAPI types at the load boundary.
[Loaded effects analysis/CSVs](../experiments/rt-component-runtime/loaded-effects-analysis.md)
compare actual loaded allocator versions, partial-publication rollback,
superseded and duplicate removal, and damaged-current removal refusal/retry in
separate KVM guests. These two runtime exports describe directly linked private
source call sites; the selected Linux helper registers no callbacks, timers or
work. General source registration discovery and live Linux routing remain open.

`link/compiled/program_migration.c` couples independently loaded registrations to
the existing migration writer. Begin takes the candidate's actual journal,
checks its selected load handle and pins its reference in the migrating state.
Generated copying and advance occur while the closed, drained writer is reserved.
Abort retains the descriptor as prepared; commit publishes it and archives the
actual completed journal with that reference before another transaction starts.
Saved tokens and the loaded candidate must both match. A failed inverse keeps
the writer and reference reserved for repair. Cold-owner serialization covers
the reference/journal updates after the underlying writer operation returns;
ordinary source calls read none of this metadata.
[Loaded layout analysis/CSVs](../experiments/rt-component-runtime/loaded-layout-analysis.md)
compare original allocator source in independently loaded 32/40-byte graphs,
actual map-state migration, cancellation, publication rollback, checked reverse
migration and old-descriptor retirement. One private object has no escaping
aliases; both inactive storage allocations stay resident. Complete Linux object
and producer discovery, pointer rebasing, physical reclamation, compiled ELF/BTF
preparation and live BusyBox-path routing remain open.

[Independent mapping-accounting loading/CSVs](../experiments/rt-component-runtime/vm-loaded-analysis.md)
now exercise the same compiled reference/effect policy on original Linux
`vm_stat_account`, extending it beyond allocator hints. Actual old BPF syscalls
hold nonzero accounting while replacement loading and publication refusal leave
all 1,216 owned bytes intact. The next compatible graph shares the same typed
map; source calls access it directly and old-reference retirement preserves the
new exports. This remains one private object under BusyBox workload, with live
kernel entries and complete caller/context closure still open.

[Accepted inputs across independently loaded layouts/CSVs](../experiments/rt-component-runtime/loaded-arrivals-analysis.md)
now exercise `link/compiled/arrival.c` with the actual load/reference/migration
manager. Stable scalar operation records survive loading, closed entry,
cancelled copying and publication rollback. Saved acceptance claims the exact
input and its bound execution segment under one writer; saved claimant permits
completion once. Separate native/eBPF KVM matches 144 accepted operations and
304 original allocator calls, including deferred acceptance during copying,
stale-command refusal after record reuse and retirement with a new accepted
entry pending. The preceding layout mode passes. This extends private component
execution; source continuations and live caller/context integration remain open.

`link/compiled/storage.c` retains a prepared map independently of component code.
The serialized data owner acquires its descriptor through the existing stock
map-ID helper while a producer reference remains, and ends that lifetime
explicitly. Code removal leaves data owned. Failed acquisition preserves the
owner/reference, and delayed releases carry their saved ownership handle so
numeric descriptor reuse cannot make them close a fresh reference. This grants
no pointer authority, layout compatibility or discovery; complete data-user and
producer membership remains the owner's obligation.
[Storage ownership analysis/CSVs](../experiments/rt-component-runtime/owned-storage-analysis.md)
reproduce lost accounting without that reference. With compiled ownership,
separate native/eBPF KVM matches 304 original accounting calls, 17 loads and 16
publications, preserving all 1,216 owned bytes and map identity through eight
complete code removals and fresh-code reactivations. Absent publication rollback
preserves completed data. Explicit final data release eventually removes the
map ID. The previous accounting mode passes; real caller/context closure and
live BusyBox binding remain open.

`link/compiled/storage_arrivals.c` checks object destruction against both execution
holders and associated accepted operations. Its streaming scan counts waiting
or claimed input even with no active frame. Removal requires absent/closed
entries, a complete fresh zero scan and the saved storage ownership handle.
Object-bound acceptance shares that writer and refuses when the reference has
ended. Raw descriptor release remains separate and requires caller lifetime
obligations, including during reference rotation. These operations grant no
pointer/layout facts; complete object-user and producer membership is supplied.
[Data lifetime and input analysis/CSVs](../experiments/rt-component-runtime/data-arrivals-analysis.md)
reproduce state loss when pending input is omitted. The repaired separate
native/eBPF KVM pair preserves 145 accepted operations and 338 original accounting
calls across eight code removals/reactivations. A claimed client completion also
retains data after source code and frames are gone. Stale scans, stale ownership
and post-destruction input refuse. Both preceding modes pass. Data inspection is
management work; ordinary Linux calls remain unchanged, with live integration open.

`link/compiled/entry_set.c` owns all programs of a component's supplied entry list.
Failed or incomplete preparation cannot publish; earlier successful loads stay
owned for rollback. One typed, drained publication binds the complete ready
version, and fresh inspection makes an old version unreachable before its
entries close in reverse order. Saved handles protect descriptor reuse; failed
close retains ownership for retry. There is no fixed product entry capacity.
[Multi-entry loading analysis/CSVs](../experiments/rt-component-runtime/entry-set-analysis.md)
compare two actual roots per accounting object in separate native/eBPF KVM,
including real second-entry rejection and actual held old calls. Source calls
remain direct. Complete entry/caller discovery, effect/layout integration and
live BusyBox binding remain open; the preceding data-lifetime mode passes.

`link/compiled/entry_set_effects.c` retains a complete loaded set with its actual
registration journal. Typed publication applies all entry targets under the
existing shared writer and reverses partial failure. Retirement removes that
journal before making any member closable; inverse refusal preserves every
descriptor and the closed current binding. Detached old removal preserves new
registrations. Close and clear cannot bypass a published or partially applied
journal. [Entry registration analysis/CSVs](../experiments/rt-component-runtime/entry-set-effects-analysis.md)
compare real two-entry accounting objects in separate native/eBPF KVM, including
eight partial-publication reversals, a retained failed inverse and nine removals.
The no-registration retirement control leaves two stale exports after closing
their references. The preceding loading mode passes. These are supplied runtime
exports; source registration/producer discovery and live BusyBox binding stay open.

`link/compiled/entry_set_migration.c` reserves the existing migration writer for a
complete ready set and its actual journal. Every member stays retained until
generated copying and publication finish or the actual transaction aborts.
Tokens and selected set reject delayed or wrong-set commands; completed journals
are archived with the whole set. [Complete-entry layout analysis/CSVs](../experiments/rt-component-runtime/entry-set-layout-analysis.md)
compare original allocator source in two-entry 32/40-byte objects under separate
native/eBPF KVM. Eight cancellations, eight partial-publication reversals and
four checked inverse refusals preserve post-drain state across 288 Linux calls.
The prior accounting mode passes. Discovery, alias rebasing, source registration
idioms and live BusyBox binding remain open; ordinary Linux calls are unchanged.

[Complete-entry input conservation/CSVs](../experiments/rt-component-runtime/entry-set-arrivals-analysis.md)
now combines unchanged `link/compiled/arrival.c` with actual complete-entry loading,
registration journals and generated 32/40-byte migration. Bound claims reserve
the exact accepted scalar input and its execution segment under the same writer
as publication. Separate native/eBPF KVM matches 152 accepted/completed inputs,
304 original allocator calls and 696 full arrival records. Waiting input survives
loading, cancelled copying and partial publication; a claimed replacement entry
and another waiting operation remain intact through every old descriptor close.
Both new roots execute their queued work once, and saved tokens protect record
reuse. The prior layout mode passes. Complete context/user/producer and alias
discovery, source continuations and live BusyBox binding stay open; ordinary
Linux calls and both compiled source objects remain unchanged.

[Independently loaded runtime handover/CSVs](../experiments/rt-component-runtime/entry-set-runtime-analysis.md)
now exercise actual owned descriptors for the complete allocator manager closure.
A separately admitted C handover uses product load/program/execution/drain/link
code without calling the runtime it replaces or reading its migration journal.
Four actual held runtime syscalls and four saved migration continuations retain
the old descriptor until their original calls or terminal cancellation return.
Separate native/eBPF KVM matches nine runtime loads/closes, eight replacements,
152 completed inputs, 304 original allocator calls and all source/control states.
The C++ publication contract also includes supplied exported storage types;
equivalent linked declarations share one version and incompatible layouts refuse.
The preceding arrival mode passes with all complete streams unchanged. Runtime
record layouts and this handover remain fixed; general task/producer/alias
membership, source effects, physical reclamation and live BusyBox binding remain
open. Original Linux bodies and direct source objects are unchanged.

[Four CPU-local records in one layout epoch/CSVs](../experiments/rt-component-runtime/entry-set-percpu-analysis.md)
now use actual stock per-CPU maps with the compiled complete-entry migration,
journal and arrival protocol. Generated copying advances each matching old/new
CPU cell once; publication refuses until all four supplied objects finish.
Separate native/eBPF KVM matches 152 CPU-selected entries, 304 original allocator
calls and full four-record matrices. Every source call preserves the other
three cells. Partial-copy cancellation, an inverse refusal after three copies,
partial journal rollback and pending input survive; 56 incomplete publications
and eight repeated copies refuse. The original provider bodies are unchanged.
The prior runtime-handover differential passes with all 13 streams unchanged.
Four CPUs are reserved fixture resources; kernel per-CPU placement, hotplug,
general object/alias/producer discovery and live BusyBox binding remain open.

[Joint drain of two CPU-local source pointers/CSVs](../experiments/rt-component-runtime/entry-set-concurrent-analysis.md)
now measures two executing callers on different CPUs and a third conserved
input. Finishing one caller still refuses migration, publication and descriptor
retirement; only the complete supplied inventory permits the layout epoch.
Separate KVM guests match 160 completed entries/320 original Linux calls.
Runtime policy remains compiled C, with unchanged direct source subprograms,
stock verifier budgets and streaming inventory primitives. General Linux
holder discovery and live BusyBox entry binding remain open.

[Concurrent input replies across allocator migration/CSVs](../experiments/rt-component-runtime/racing-arrivals-analysis.md)
now exercise two producers retrying across the migration writer's release.
The existing compiled arrival operations return each caller's scalar ticket;
the compiled test entry now transports it through that caller's own request
context. Both KVM guests preserve and complete 168 inputs/336 original Linux
calls through cancellation, journal rollback, layout publication and descriptor
closure. A diagnostic shared reply returns another producer's ticket and the
existing claim check refuses it without losing input. Source objects and product
arrival policy are unchanged. General producer discovery and live BusyBox entry
binding remain open.

[Concurrent claims after layout publication/CSVs](../experiments/rt-component-runtime/racing-claims-analysis.md)
exercise two callers for the same input and logical entry slot on distinct CPUs.
The existing compiled bound-claim operation admits one caller and refuses the
other; one pending reservation survives old descriptor closure and completes
once. Both KVM guests finish 168 inputs/336 original Linux calls with complete
state matching the preceding producer test. Source objects remain unchanged.
Claims through distinct slots and live BusyBox entry binding remain open.

[Execution ticket namespace repair/CSVs](../experiments/rt-component-runtime/slot-tokens-analysis.md)
fix a false quiescent state reproduced in native/eBPF KVM. Two local slot
counters both issued ticket 1; swapped completion requests cleared two records
while their actual source calls still ran. Reservations now use the inventory
writer's distinct ticket, shared with the bound input claimant. All sixteen
wrong-slot completions refuse without changing either held record. Both guests
finish 168 inputs/336 source calls, and actual manager replacement passes again.
Public layouts remain fixed. Inventory lifetime and membership must stay stable;
old local-counter reservations must finish before adopting the new protocol.
General holder discovery and live BusyBox entry binding remain open.

[Bound input and execution completion/CSVs](../experiments/rt-component-runtime/bound-completion-analysis.md)
replace the allocator entry's separate input completion and execution release
with product C `ebpfos_arrival_complete_bound`. Both tickets and states are
checked under one writer before either record changes. Wrong-slot and pending
finishes refuse unchanged; matching duplicate completion returns already-done.
Both KVM guests finish 168 inputs/336 original calls with eight concurrent
single-success finish pairs, and fresh actual manager replacement passes.
The caller retains the actual terminal result and retries only completion.
Public layouts remain fixed; general source-return discovery and live BusyBox
entry binding remain open.

[Runtime handover over CPU-local allocator records/CSVs](../experiments/rt-component-runtime/percpu-runtime-analysis.md)
combine actual manager replacement with two retained source pointers and the
four-record layout epoch. Four saved manager continuations complete successful
layout publication before retirement; four held manager calls finish while both
source pointers remain in their original graph. Separate KVM guests match nine
manager loads/closes, 160 source entries/320 Linux calls and complete state.
The same two physical map IDs survive all compiled manager handovers. Bootstrap
now retains actual map objects before descriptor reuse instead of rediscovering
their names. Manager and independent-handover layouts remain fixed; general
holder discovery and live BusyBox entry binding remain open.

`ebpfos_arrival_defer_bound` returns a pending bound input to waiting before
source entry. It retains acceptance, operation and arguments, clears its claim
and releases its pending execution reservation under one writer. A later
dispatch takes a fresh ticket; the old owner relinquishes the input. Executing
or saved segments refuse, so this operation cannot replay completed source
work or replace a source continuation. Entry owners still supply the stable
pair association and mark execution before invoking source code.

The allocator's [pending-input layout handoff](../experiments/rt-component-runtime/pending-handoff-analysis.md)
uses that compiled operation after actual old calls finish. A pending input alone
still pins the old version; returning it to waiting permits joint layout
migration. It remains accepted through aborts and publication, then a new claim
runs it in the new graph after old entries close. Complete input/slot records
and separate-native KVM output check this combined protocol, including actual
manager replacement. General entry ownership and live BusyBox binding remain open.

Migration abort and publication now claim the cursor's command phase before
validating the retained token and changing the journal. A transaction writer
alone did not exclude two calls already inside recovery: an old held abort
could terminate a newer transaction. Abort/publish command ownership prevents
that reuse until the owning command finishes. Failed inverses return the
command phase to copying while retaining the inventory writer for repair.
Actual generated copies and cursor advance remain serialized by their owner.
[Separate-KVM counterexample, repair and manager replacement](../experiments/rt-component-runtime/abort-command-analysis.md)
retain the measured scope. Existing old-protocol calls must finish before
adopting the command protocol.

Generated object migration now reserves a copy command before accessing either
layout and releases it after the final store and progress update. Abort,
publication and another copy refuse during that command; a completed index
cannot replay stores. A migrator refusal returns to copying without advancing,
so repair and retry still hold the transaction writer. The
[copy-store differential](../experiments/rt-component-runtime/copy-command-analysis.md)
reproduces actual BTF-generated stores after a former abort returned, then
checks the repaired protocol and actual manager replacement in separate KVM
guests. Code retirement still waits for actual invocation return.

Component migration now retains its actual registration journal and set state
before completing the owned recovery/publication command. Prepare returns a
positive retained token only after journal work; a refused command cannot retain
another command's result. The composite owner archives metadata, then completes
the binding and releases the writer, with no later domain/registration writes.
[Journal-retention counterexample and KVM measurement](../experiments/rt-component-runtime/retention-analysis.md)
shows the old wrapper marking a newer migration ready, and checks abort and
publication retention with actual manager replacement. Code lifetime still
extends to invocation return; ordinary component calls use the same direct code.

The [real BusyBox entry loading differential](../experiments/rt-component-runtime/rseq-entry/analysis.md)
uses compiled `load.c` to supply a tracing attachment's BTF target and expected
context to the stock loader, register its link and close that registration.
Original `__x64_sys_rseq` executes through a direct subprogram call on65 BusyBox
startup entries and64 explicit entries, with matching separate-native output.
The nonzero-return condition is specific to this unsupported-syscall stub;
zero-returning or void file operations cannot use that interface as full
replacement. There is no restored native route or native fallback branch.
Two-version switching and stateful Linux caller closure remain separate work.

Compiled `tracing.c` now owns a real tracing binding's pending program and
last quiesced epoch. Its cold update uses the existing BPF_LINK_UPDATE command;
L1 publishes a compatible non-sleepable native tracing image and drains old
callbacks before returning. Refusal retains the prior registration and epoch.
The [real BusyBox entry switch](../experiments/rt-component-runtime/rseq-entry/switch-analysis.md)
checks eight held callbacks and forty refused updates in separate native/eBPF
KVM runs. Ordinary source calls inspect no journal. This is a code-only
stateless entry switch: shared-layout changes require the full ownership and
all-user quiescence protocol; physical code freeing remains separate.

The [real-entry inverse](../experiments/rt-component-runtime/rseq-entry/remove-analysis.md)
uses existing BPF_LINK_DETACH through compiled `load.c`. Generic L1 native
non-sleepable tracing detach removes the entry and drains callbacks while
retaining any descriptor-held link object. `tracing.c` journals REMOVING,
then DETACHED before descriptor cleanup; refusal preserves a live binding,
and cleanup refusal retains detached state for retry. Epochs survive removal
and advance on rebind, so an old inverse cannot remove a later registration.
A retained duplicate descriptor cannot update a detached link into activity.
The KVM differential establishes this runtime registration inverse, not source
timer/work effect closure, full BusyBox group routing or physical code freeing.

`link/compiled/tracing_set.c` journals code-only publication of a set of real native
entry registrations. It retains old descriptors, reverses a refused prefix in
reverse order and blocks new publication during incomplete recovery. Shared
layouts and each root's immutable direct-call graph must remain compatible;
it does not provide an atomic all-root view or layout switch. `load.c` passes
source field declarations to the existing loader. The
[three-entry BusyBox filesystem differential](../experiments/rt-component-runtime/native-entry/analysis.md)
executes original drop/proc/open bodies over actual objects, checks a live
file-mode write and retains the earlier registration-inverse regression.
Generic L1 exclusive typed body replacement preserves zero returns without
native fall-through; ordinary source calls inspect no runtime journal.

The [filesystem set lifecycle](../experiments/rt-component-runtime/native-entry/lifecycle-analysis.md)
extends `tracing_set.c` with reverse-order incremental removal and compatible
reactivation. A retained cursor advances only after synchronous detach and
owned descriptor cleanup; ABSENT and a new set epoch appear after the last
inverse. Failed activation reverses its applied prefix and retains recovery
state on inverse failure. Old incarnation commands cannot operate on rebound
entries. The actual BusyBox group tests partial removal, duplicate-target
activation refusal and open-file progress across absence, with unchanged
source bitcode and field authority.

The same compiled load/publication/inverse code now serves the
[BusyBox directory/accounting group](../experiments/rt-component-runtime/native-entry/setup-analysis.md).
Its two original entries use separate per-function authority; mapping
accounting writes actual mm totals and returns through a void native ABI.
Actual BusyBox calls reach both compiled versions. A candidate that dereferences
a nullable inode operations pointer still refuses in its real entry context.
No runtime algorithm or verifier rule changes for this additional group.

The [exec setup differential](../experiments/rt-component-runtime/native-entry/exec-analysis.md)
adds original `bprm_stack_limits` to the same publication set. Its per-function
authority permits only the source's live `linux_binprm.argmin` write. Actual
held execs finish in one version, and success/E2BIG results match separate
native Linux. This uses the existing compiled runtime and compatible layouts;
it does not close all live layout users or general source registrations.

The [scheduler-state differential](../experiments/rt-component-runtime/native-entry/sched-analysis.md)
uses the same compiled runtime for five entries, adding original virtual-time
average and eligibility bodies over live run queues. Only the average's two
source-written fields gain authority. Scheduler calls remain active on other
CPUs, so final conservation is checked after synchronous registration removal.

The [load-decay differential](../experiments/rt-component-runtime/native-entry/load-analysis.md)
uses six entries in this same compiled runtime. The added original is a pure
scalar load calculation with an immutable source table. Its published calls
and a separate replay against actual native returns are reported independently;
missing native callable BTF remains a binding refusal.

Fresh tracing sets use `EBPFOS_TRACING_SET_INITIALIZER(count)` and publish with
`set_bind`. [Initial publication recovery](../experiments/rt-component-runtime/native-entry/bootstrap-analysis.md)
shows why initialization must enter the same journal as reactivation: real
descriptor exhaustion after the first member otherwise left a partial set
that the group inverse could not remove. Reversal preserves binding epochs;
the initializer is never applied to used storage.

The [eight-entry BusyBox VMA run](../experiments/rt-component-runtime/native-entry/merge-analysis.md)
uses the existing compiled publication ledger for two more original Linux
entries and their local helper. Mapping split/merge results match separate
native Linux; layouts and publication semantics stay compatible.

The [two-component BusyBox run](../experiments/rt-component-runtime/native-entry/multi-analysis.md)
instantiates the compiled tracing-set API independently for eight-entry and
three-entry components. Each has its own journal and epoch; source calls have
no journal lookup. Compatible switching and removal pass KVM differentials.

The [candidate program journal](../experiments/rt-component-runtime/native-entry/prepare-analysis.md)
owns an unpublished loaded-program prefix in compiled C. A verifier refusal
releases that prefix, preserves epochs and keeps stale cleanup from closing
a later descriptor incarnation. Maps and complete object preparation remain
separately owned.

The [actual allocator entry run](../experiments/rt-component-runtime/native-entry/allocator-analysis.md)
instantiates the compiled tracing-set policy for a third component, owning its
own typed registration and epoch. All three components run under BusyBox,
with independent synchronous removal and unchanged live data layouts.

The [four-component BusyBox wait step](../experiments/rt-component-runtime/native-entry/wait-analysis.md) adds original pid_child_should_wake as a fourth independent compiled registration set. Thirteen actual entries retain whole-call versions, three other journals and synchronous inverses. Separate native/compiled KVM passes 230 checks; fresh prior mode passes 181. Independent waiters and CPU roles repair observed diagnostic progress failures without weakening map ownership or adding an ordinary-call runtime gate. General source effects and all-user layout migration remain open.

The [resumable BusyBox publication step](../experiments/rt-component-runtime/native-entry/stepped-analysis.md)
adds compiled `tracing_set_update_begin/step/recover`. Begin owns a copied
target list; token-bound invocations publish one compatible entry and retain
recovery progress between requests. Four components pass 323 KVM checks,
including every eight-entry failure prefix; the synchronous API passes a
fresh 230-check regression. Individual grace periods remain synchronous.

The [BusyBox cancellation/recovery step](../experiments/rt-component-runtime/native-entry/recovery-analysis.md)
adds token-bound cancellation and one-entry inverse progress in compiled C.
A refused inverse retains its prefix and recovery state. The synchronous API
uses the same inverse steps. Eight cancelled prefixes, seven actual typed
inverse refusals and 64 native-matching completed file effects pass in KVM;
source layouts and ordinary component executable sections remain unchanged.

The [fifth BusyBox component measurement](../experiments/rt-component-runtime/native-entry/fault-analysis.md) applies the existing compiled loader/tracing-set runtime to original `fault_in_kernel_space`: fourteen actual entries in five groups. Separate KVM matches 96 boundary/vsyscall faults, 256 mapped-page values and nine BusyBox outputs; eight held switches preserve four other journals and removal reaches ABSENT epoch ten. The ordinary source path reads no publication journal; diagnostic timings do not establish zero total overhead. Full source effects and joint all-user migration remain open.

The [native-import candidate measurement](../experiments/rt-component-runtime/native-entry/random-analysis.md) repairs inherited helper sections in the C++ packager and runs the existing compiled candidate batch through actual native-call refusals. Separate KVM passes 709 current checks and a fresh 293-check five-component regression. Two private original randomize_page versions execute 128 native-recorded inputs, but the actual TRACING entries refuse the retained SYSCALL-only native-set filter: replacement stays fourteen originals in five groups. A failed load closes both unpublished candidates while preserving every live journal; no kernel rule or native registration changes.

The [sixth BusyBox group](../experiments/rt-component-runtime/native-entry/sigabi-analysis.md) adds the configured original sigaction_compat_abi entry: fifteen real Linux entries, with this image's weak compatibility hook explicitly empty. Separate KVM passes 352 current checks and a fresh 709-check preceding native-import regression. Eight calls remain in one version while their callers hold signal locks;32 raw signal-action/mask/restoration cases and nine BusyBox outputs match native, and the registration inverse preserves five journals. This does not exercise compatibility-enabled flag mutation or change a source layout.

The [tracefs callback measurement](../experiments/rt-component-runtime/native-entry/tracefs-analysis.md) extends real BusyBox replacement to sixteen originals in seven groups. Original tracefs_d_revalidate uses the existing checked read-only source interface; no native dependency or new rule. Separate KVM passes 422 current checks and a fresh 352-check preceding pair: eight held switches, 32 path/file cases, an open file retained across all epochs and exact callback result/count prefixes. Entry removal preserves six journals. Instrumented four-case batches measure 41.401 us native versus 79.235 us compiled; no zero-overhead claim. Source layout migration remains open.


The [SHA component runtime sequence](../experiments/rt-component-runtime/sha-init/README.md)
uses two closure-complete exported Linux initializers without native callees.
`link/compiled/extension.c` joins actual BPF-to-BPF binding with the execution
inventory and export ledger. `link/compiled/extension_layout.c` reserves that writer
across generated object copies, direct-code patching, export publication and
failure inverses. The new graph opens only after all three agree. The owner
supplies complete objects/users and disjoint inactive destinations. Inverse
publication uses synchronous link detach before descriptor close; final file
release can otherwise lag behind admission. Exact-link ownership prevents an
old detached descriptor from unpatching a later same-program registration.
General discovery, source timer/work producers and independent whole-runtime
handover remain outside this private component measurement.

The [public-definition owner fallback and CSVs](../experiments/rt-linking/public-owners-20261027/analysis.md)
extend ordinary export discovery to strong public definitions that the private
storage route refuses. The existing private requests remain unchanged. The
owner function selects the original source unit; it supplies no callable
permission. Definition binding still precedes optimization and retains the
actual native type, storage and read-only initializer checks. Whole-image and
frozen results are conditional source plans; final native and object ownership
checks remain separate.

[Proc root execution and CSVs](../experiments/rt-linking/proc-root-data-20261027/analysis.md)
exercise a shared inode getattr binding that reads the original mutable
proc_root object. Two unchanged-source native generations observe live link
counts after actual proc directory creation/removal, through ordinary stat
and a kernel worker. Both public interfaces restore the original method and
release code after journal/module removal. The inode table stays unchanged;
its mutable descriptor still prevents private copying. Separate native boots
retain their own process totals and check the same Linux link-count relation.

The [read-only function-address/RT execution step](../experiments/rt-linking/function-address-20261027/analysis.md) binds the original scheduler-class object before native optimization and records the existing method ABI result before removing that initializer. Internal scheduler_preempt_check diagnostics use the same Session and rt session interfaces for two unchanged-source generations. Each interface checks 1,280 immediate RT preemptions, 528 replacement entries and original class identity, then restores and retires both journals. Native staged exceptions only; shared class methods retain the original table.

The [record-padding and symlink execution step](../experiments/rt-linking/record-padding-20261027/analysis.md) compares undefined padding only outside complete C record members, retaining live fields, poison and union storage refusals. Internal symlink_check diagnostics use Session and rt session for two unchanged-source bpf_symlink generations and the original simple_symlink_inode_operations object. Each interface creates, reads and removes 1,280 bpffs symlinks, records 512 replacement entries, restores both journals and releases code. Shared-method selection and native staged-exception scope remain explicit.

`python3 -B -m runtime.process.namespace_check --help` is an internal execution diagnostic over Session or rt session. It builds unchanged namespace source versions, checks held inode methods from stock workqueues on four CPUs, retains/revokes two views and compares original allocation addresses with a separate native boot. [Execution, alias repair and CSVs](../experiments/rt-linking/namespace-bindings-20261027/analysis.md) retain all partial attempts and distinguish loaded module BTF from module reference counts. Actual native IR maps retained data symbols at cold preparation; source copyability/refusals stay intact.

[Original timekeeping data and scheduler-class execution](../experiments/rt-linking/timekeeping-bindings-20261027/analysis.md) installs the genuine original `offsets` export and exercises two unchanged-source time conversion generations alongside the shared RT-class interval method. Both public interfaces run four-CPU workers, observe live original-state updates, restore methods, close journals and release all source leases after provider removal. Separate native boots check the same stock relations. The internal [diagnostic](../tests/timekeeping-views/README.md) adds no public interface or replacement-body checks. Inode and socket regressions use the same SDK image. Native staged exceptions and finite execution scope remain explicit.

[Original filesystem parameter-table execution and CSVs](../experiments/rt-linking/mount-parameters-20261027/analysis.md) take the generic pointer/integer initializer comparison into real ramfs/tmpfs mounts. Two unchanged-source generations import the original parameter arrays. Both Session and rt session compare permissions, ownership, limits, expected parser errors and file data with separate native boots, then restore methods and retire both source leases. The [internal diagnostic](../tests/mount-parameters/README.md) uses global parser journals through original filesystem-context tables; the same-image combined regression checks private inode/socket bindings alongside shared scheduler classes. Native staged exceptions and finite execution scope remain explicit.

[Original process/thread proc lookup-array execution and CSVs](../experiments/rt-linking/proc-base-bindings-20261027/analysis.md) exercise two complete unchanged-source generations through held process and thread directory inodes. Both Session and rt session match separate native boots, preserve asynchronous object methods after unlink, restore revoked methods and retire code after creator drain. The original helper and arrays stay in the kernel. The internal proc_base_check diagnostic accepts already-built diagnostic fixtures and their original source IR when replaying after SDK cache loss; object_exec_check can similarly read native-builder source-unit inputs. These are test inputs over the existing public interface. Scheduler classes remain shared, and all Linux source replacements are native staged exceptions.

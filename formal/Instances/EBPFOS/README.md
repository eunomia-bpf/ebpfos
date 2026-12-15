# Mapping the calculus to eBPFOS

This directory includes a checked scalar-leaf ISA/source instance and the
general eBPFOS source map. It does not prove that all Linux code refines the calculus. The Lean
proofs quantify over component bodies and admitted switch schedules. The
locations below must discharge their premises before a concrete kernel run
can be called an instance. Several general obligations do not yet do so. The restricted instance below
discharges its selected bodies while stating the native platform contract. No verifier,
JIT, kernel call path or runtime check is added by this development.

## Checked scalar leaves

`Scalar.lean` models the actual MOV64/MOV32 and EXIT fields of `bpf_insn`.
`scalar_trace` proves every instruction history refines the extracted
constant-return source and preserves every memory address. `scalar_terminates`
constructs the complete run, ruling out an empty-relation shortcut. `bridge`
constructs the execution bridge for reachable register states. It is an ISA
proof model, not an interpreter installed in eBPFOS.

`Leaf.lean` derives own/peer preservation for arbitrary representation invariants
and observation-preserving coexistence of the source leaves. `Entry.lean`,
`certified_entry_history` and `certified_entry_guarantees`, connects instruction
histories to scoped operation traces and the running-system theorem. Body
admissibility is derived; it is not assumed as an instruction-step premise.

[scalar_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/scalar_certificate.h)
in the shared LLVM effects tool reads a complete source definition and its
exact ELF symbol extent. It emits the instruction fields and source result;
Lean proves their correspondence before deployment. The orchestration command
is [scalar.py](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/scalar.py).
The generated certificates in `Generated/` come from both compiled versions;
`CertifiedLeaves.deployed_certificate` supplies the whole deployed family.
Unsupported instructions and effects receive no certificate. This is functional
translation validation, not a replacement for the upstream safety verifier.

The actual source leaves are [scalar_leaf.bpf.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/scalar_leaf.bpf.c).
The separate [load anchors](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/scalar_leaf_entry.bpf.c)
retain native-callable global subprograms. `cell_callable` and `entry_export`
select the named subprogram and check its native interface; the anchor is not
called on the patched Linux path. The [retired controller](https://github.com/eunomia-bpf/ebpfos/blob/597dbed93e218c7162fe7306f2f8d8b1b07171df/runtime/tests/scalar_leaf_check.c)
used entry links to retain both program objects and run the versions in
separate cgroups. It upgraded one scope and restored its old generation
while the other scope and native peer kept their own selections.

The LLVM parser/object reader and C frontend remain trusted extraction
interfaces. The normal verifier admits the programs, but no theorem here proves
the entire verifier or x86 JIT. Native kernel boundary, publication, lifetime
and dependency contracts remain explicit as required by mixed trust. The
scalar body has no memory accesses; this does not extend its certificate to
arbitrary changed bodies or imply general source/LLVM/JIT correctness.

`MixedTrust.lean` places certified scalar bodies beside an arbitrary native
body relation. The fixed `compiled` classification selects the mathematical
body definition, independently of its proof tier; it is not an executable
version test. `checked_contracts` proves own and directed peer preservation
for verified leaves and effect compatibility for two verified leaves.
`checked_leaf_run` supplies the selected body's actual exported instruction
execution. `evidence` and `initial_world` require only still-unchecked local
contracts from native surroundings, plus the stated native scope, structure
and lifetime facts. This connects the mixed-body instance to the joined theory;
it supplies no compiler or execution bridge for arbitrary native peers.

`Memory.lean`, `certified_after_transfer`, constructs the same exported
instruction run after a retained-state representation transfer and proves
that retained values agree. The selected scalar leaves access no heap cells,
so their code requires no field relocation. This does not certify layout
changes for arbitrary kernel bodies or a concrete native migration routine.

## Polling a volatile flag

[`SafePoll.lean`](SafePoll.lean) covers two loop blocks in the
[polling controls](../../../tools/componentizer/tests/protocol_loops/program.c)
after a successful map lookup. `fetch_block` uses the instruction decoder
on the block image. `shape_unique` rules out substituting a counted poll
for a plain one or changing the initial counter in a progress claim.

The counted block tests the old low word after a 64-bit decrement.
`counted_back` proves exactly when it branches back, including the final
iteration where the decrement wraps. An initial counter of seven permits
at most eight flag reads. `busy_exact` shows that a permanently busy flag
uses all eight reads and prevents the plain loop from exiting.

The safe profile supplies no protocol grants. `safe_plain` rejects the
plain block for every claimed shape, independently of declaration tags.
`checked_stops` also covers a conditional extension with a resident
contract for the exact entry, block and observed cell. It needs a bound
on producer work, bounded service and visibility of completion. This
extension is a proof premise only. The kernel does not consume this table.

`checked_run` connects this bound to the fetched instructions. Starting
with arbitrary values in R1 through R3, each flag load consumes one
observation. A plain poll takes two instructions per observation. A
counted poll initializes once, then takes nine instructions for a busy
sample or two for a clear sample. For a count of seven, `busy_run` gives
exactly 73 instructions on a permanently busy flag. An immediately clear
flag needs only three. Both paths stop just before the following value
load. `past_exit` excludes any longer run of the same block.

Stopping at the read limit does not establish that the flag cleared.
For an initial count of seven, a zero on the eighth read takes 66
instructions. Eight busy reads take 73. Both paths make eight reads.
`timeout_iff` characterizes the longer path using just the samples up
to the last permitted read.

`exit_registers` distinguishes these outcomes at the end of the
counted block. A zero sample leaves R2 at zero and R1 at the unused
count. Exhaustion decrements zero, leaving all bits set in R1 and R2
and zero in R3. Thus `exhausted_iff` lets a reader distinguish the two
outcomes from R2 alone, before the next instruction changes it.

`progress_iff` characterizes the sample streams compatible with the
producer budget. Starting at zero-based index `work * gap`, all samples
must be zero. Earlier zeros may be transient. The converse constructs
one possible schedule, so it gives no evidence about a real producer's
progress. If the initial count reaches that index, `deadline_run` shows
that the fetched block and a plain poll on the same stream stop at the
same first zero. For every smaller count, `timeout_possible_iff` gives
a compatible stream that exhausts the counter. Neither result guarantees
the value of a later read.

For a producer deadline `d = work * gap`, `clear_budget_iff` gives two
necessary and sufficient conditions for a guaranteed clear exit from
the fetched block within a given instruction budget. The initial count
must be at least `d` and the budget must cover `3 + 9 * d` instructions.
A stream that stays busy until index `d` attains that cost. Extra
instructions cannot compensate for too few reads.

The proof assumes a stable code image, correct entry and cell binding,
and a readable flag at the address in R0. It covers only these instruction
forms. Instruction counts imply no scheduling latency bound or guarantee
about translation to native instructions.

## Object lifetime and factory return

The general extension is `Core/Objects.lean`; `Core/ObjectSystem.lean` shares
its bindings with dependency leases, and `Core/ObjectRecovery.lean` proves
factory return without changing existing objects, layouts, references or data.
Only affected required entries need checkpoint values. Methods of objects born
after the checkpoint stay runnable through framing.

| General rule | eBPFOS implementing code | Exact contract |
|---|---|---|
| `Step.create`, `Descriptor`, `Fits` | [operations.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/operations.c), `ebpfos_operations_reserve/resolve`, captures creation-time selection and retains the resolved map. `cell_callable`/`cell_layout` in [function_contract.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_contract.h) and operations-map BTF checks compare method interfaces. | Fresh logical identity and correct initialized object storage come from the native allocator/type contract. The model does not add an allocation-time stack or dependency scan. General generated owned-layout correctness is not supplied by a nominal tag. |
| `EntryReference`, `retain`, `release` | Linux `get_file`, `fget` and `fput` in [fs/file.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/fs/file.c) and [fs/file_table.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/fs/file_table.c); operations-map `ebpfos_operations_get/put`. | References describe existing ownership, including active borrows; there is no new per-call counter. The concrete ownership inventory must include every escaped pointer/callback. |
| `descriptor_history`, `selected_method`, `method_layout_after_history` | Objects retain `owner->bound` or `file->ebpfos_operations`; ordinary operation-table calls use the stored table directly. | Caller-view changes cannot rebind a live object. The type fact connecting compiled field offsets to the retained representation is a separate source/verifier contract. |
| `method_resident`, `object_prevents_retirement` | `ebpfos_operations_get`, operations-map function bindings/program references, and `operations_owner_rcu`. | Closing the controller's version fd is not permission to reclaim code still owned by an object. |
| `Step.remove`, `system_removal_available` | `ebpfos_operations_owner_put`, `operations_owner_rcu`, `ebpfos_file_view_free`, and original final-file-release ordering. | Original references, callers and dependencies must drain. Logical removal erases freed-object bindings; it is not a new entry-link transaction inserted into `free`. |
| `factory_return` | `rt_component_version_update` and the existing entry/table journal publish a restored factory. Existing object tables retain their original maps. | Saved providers are retained; dependency and boundary conditions remain required. No old heap snapshot or pre-birth object list replaces current state. |

The executable [object_factory_check.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/object_factory_check.c)
uses the production component library and generated verified BPF tables. It
creates objects under both generations, returns the factory, duplicates a file
reference, closes version handles and detaches the factory. Existing objects
continue to invoke their old/new methods; future objects use the restored
native factory. Final close drains the retained code and allows module removal.
These are real kernel executions, separate from Lean builds.

That kernel case keeps one object layout and changes method implementations.
The in-process instance additionally exercises different live layouts. The
arithmetic source/JIT bridge for the kernel operation-table fixture is not
claimed by the scalar LLVM/ELF certificate; normal verifier memory admission,
native platform and cold lifetime contracts are stated separately.

## Callback argument bounds

[`SafeEntry.lean`](SafeEntry.lean) checks the object bounds of unsigned
loads through a callback argument. The resident subsystem identifies the
operations table, callback slot and argument. Its prototype and optional
promotion select the enclosing type and the byte offset of the argument
within it. Without a promotion, the argument starts at offset zero in
its own type. `member_layout` requires a nonempty member that fits in
full. `larger_view` proves that any access outside the prototype extent
requires a larger type authorized at that entry.

For example, a twelve-byte member at offset eight in a twenty-byte
object permits a four-byte load at displacement −8. Displacement +12
starts past the end. A different callback with the same prototype
cannot reuse this promotion. `recover_base` proves that the member
address does not wrap and subtracting the resident offset recovers
the base. Nonzero member placement is a proof case only.

The [TCP callback controls](../../../runtime/tests/entry_bounds.bpf.c)
illustrate the distinction. The socket argument may use the enclosing
TCP socket. The acknowledgement sample keeps its own extent. A load at
displacement −4 from the last member can read the previous field, while
the same displacement from the sample base falls outside the object.
A component's `container_of` expression supplies no additional authority.

`fits_iff` proves the signed endpoint checks equivalent to containment
for every register offset in a nonempty interval. `access_bytes` bounds
each byte of the final 64-bit effective address. `fetched_read` uses the
decoded displacement and load width. `word_borrow` connects aligned
four-byte reads to the existing field reader.

[`EntryStores.lean`](EntryStores.lean) checks a certified word store
through the same argument. The [TCP entry rule](https://github.com/eunomia-bpf/ebpfos-linux/blob/574c81e469d66091ab24f5e82a54ad8b76166543/net/ipv4/bpf_tcp_ca.c#L43-L60)
can promote a callback's socket argument to `tcp_sock`. A direct entry
whose prototype supplies only `sock` cannot use a `tcp_sock.snd_cwnd`
grant to obtain the missing extent. Conversely, a larger extent alone
supplies no field authority.

`EntryStores.check_iff` requires the buffer's write type to match the
resolved object, including when two types have the same size. Both
the operator's field selection and the actual owner's request use
the offset from the object base. The instruction uses the displacement
from the argument. `requires_promotion` derives the enclosing type
when the store crosses the prototype end. For a certified STXW and
exit, `instruction` gives the exact store event, the resulting word and
preservation of every byte outside it, even for an interior argument.

This assumes accurate resident layouts and entry bindings, a live
buffer with independently established write type and permissions, a
scalar value and the actual subprogram identity. The instruction
certificate restricts the displacement to a nonnegative signed
16-bit value. The proof covers the word writer, without establishing
kernel admission of a complete callback.

For a writer shared by multiple callbacks, `publish` checks the same
body, owner and displacement at every registration. Each registration
may place the argument at a different offset. For example, a store
at displacement four writes at byte four of an object with a leading
argument and at byte twelve if the argument starts eight bytes in.
The owner needs both requests and the operator must grant both fields.

The shared check assumes word-aligned object bases. It uses the least
nonzero such address (four) and just the resolved size. By `admits_iff`,
this check succeeds exactly when some aligned buffer would pass.
An object too large to fit anywhere therefore fails. By `relocate`,
any live, writable binding of the same type with enough capacity gives
the same permission. With a complete, nonempty registration list and
the selected argument supplied in R1, `shared_execution` derives the
single store event and final memory through exit. Changing the bindings
or policy requires rechecking the affected registrations.

Given a live object table accepted by `B3.Resident.checkObjects`,
`lookup_iff` recovers the binding from R1 and the resident entry.
Subtracting the member offset in 64-bit arithmetic finds a writable
object exactly when the original argument is at that offset without
wraparound and the type, size and alignment agree. The lookup describes
the proof obligation for a concrete call. It adds no runtime search.
For every step of the published writer, `resident_instruction` excludes
even partial overlap with any other listed object and preserves every
byte there. The table must accurately describe the live allocations
and their permissions. An address alone cannot establish lifetime
or distinguish reuse of the same storage.

`Retention.History` interleaves context instructions with the
[object transitions](../../Core/Objects.lean) and records each resulting
object state, including changes with no visible event. Before each
object transition, an abstract reference to the tracked allocation
must correspond to a real reference in that state. The reference slot
can change. Starting with a reference at the use site, B2 traces it back
to every transition. The removal rule then gives `descriptor_history`, which proves that
the original descriptor survives throughout. Removing an object and
recreating it with the same layout would break this property even if
the address and the final lookup result were identical.

For a verified entry that borrows the reference, `retained_lookup`
derives the use-site reference and transports a successful lookup to
every recorded table. Other objects may come and go. This requires a
complete history, an accurate correspondence between references and
allocations, and checked tables that represent the surviving allocation
with stable storage and permissions. The argument value and resident
entry facts stay fixed. The proof does not recover allocation identities
from addresses or cover unrecorded changes inside opaque calls.

For straight-line callbacks, `checkPath` checks the context slot selected
by the first load, any sequence of signed immediate additions to the
same register, and the source register of the field load. It rejects
instruction fields that would truncate during encoding. Given the
relocated instruction image, `path_read` derives the register value
from the fetched instructions and proves every loaded byte readable.
`Carries.unique` proves that the same context and instruction addresses
determine a unique register and value.

A callback used by several operations tables must work for every
registration. `sharedWindow` intersects their byte ranges relative to
the argument. For example, two twenty-byte objects with member offsets
eight and four give ranges [−8, 12) and [−4, 16). Their common range
is [−4, 12). Taking the smaller object size alone would miss both
limits. An empty list or an unresolved registration yields no range.

`shared_path_iff` proves that checking the instruction shape once,
matching each context slot and checking the common range agrees with
checking the path separately at every entry of a nonempty list.
`shared_read` applies the result to the register carried by the fetched
code at any listed entry. When registrations change, `reuse_iff` shows
that all previous byte bounds remain valid exactly when the new range
contains the first and last bytes of the old range. The argument slot
still needs its own check.

For a context load that admits a direct read in the original
registrations, `firstLoss` returns the least number of signed pointer
additions needed to expose a lost read. A changed argument slot or an
unresolved new registration loses the direct read immediately. If the
slot still matches, only a shrinking edge of the shared range matters.

With no additions, a byte load can start at −32768. An eight-byte
load can start at 32767 and touch byte 32774. Each addition extends
the negative reach by 2147483648 and the positive reach by 2147483647.
Clipping these endpoints to the original range is exact because every
resolved range contains the argument byte. Even if the range is less
than eight bytes long, a byte load can reach its last byte.

`firstLoss_minimal` proves that an encodable path loses its read at
the reported count and all shorter paths retain theirs. For example,
shrinking [0, 32776) to [0, 32775) preserves all direct reads. Adding
one before the eight-byte load at 32767 reaches the excluded byte.
`firstLoss_none_iff` characterizes reuse for every finite path length.
`checkReuse_iff` specializes the result to a given addition limit.
These guarantees concern the context load, additions and field load
checked by `checkSharedPath` under complete resident registration lists.

For a fixed resident layout, `recheckLoss` takes the known old window
and resolves only registrations absent from the old list. It compares
the table, member and argument together. Removing an entry leaves
every previously admitted read valid at the retained entries. An
empty replacement still fails immediately. Reordering and duplicates
do not affect the result.

`recheckLoss_eq` proves that this gives the same first failing count as
a full check. For a nonempty replacement, `loss_registration` shows
that one new entry alone witnesses the same minimum. This checks reuse
of old reads only. Dropping a limiting entry can widen the window, so
the old window cannot serve as the summary of the next snapshot.

`refresh` starts with the known old window and intersects it with the
new registrations. Two hints name current entries that set the lower
and upper bounds. The same entry can supply both. Each hint must be a
member of the replacement list and its resident view must give the
claimed endpoint. `ends_iff` shows that suitable hints exist exactly
when this candidate is the complete new window.

A removed entry can still narrow the candidate. If the candidate or
either hint fails, a full scan recovers any newly readable bytes.
`refresh_eq` proves agreement with that scan for arbitrary hints,
including empty or unresolved replacement lists. The resident layout
must stay fixed. Argument positions still need a separate check.

After a layout change, two endpoints alone can miss a third entry
whose range shrank. `refresh_across` permits skipping a live entry
only with evidence that it belonged to the old set and resolves to
the same view. Removed entries need no such evidence.

For fixed prototypes and promotion bindings, `refreshSizes` uses the
resident set of changed type sizes to decide which entries to revisit.
A larger prototype can stop fitting inside its enclosing object. A
smaller enclosing type can move the upper bound even if the prototype
still fits. `refreshSizes_eq` proves agreement with a full scan for
any endpoint hints, provided the set covers every change to the size
table. Extra types are harmless. A size becoming unavailable counts
as a change.

When only old reads need to be reused, `recheckSizes` skips the
endpoint checks. It resolves new entries and those affected by the
size changes. For any limit on signed additions, `recheckSizes_iff`
proves that the result permits reuse exactly when all previously
accepted reads within that limit remain valid. The original context
load must admit a direct read and the old window must be exact.

For example, the same callback can keep its argument slot while its
enclosing type shrinks from 32776 to 32775 bytes. At offset zero this
preserves every direct read but loses the eight-byte read at 32767
after adding one. If the prototype no longer fits, even the direct
read fails. Newly enabled reads still require the updated window.

These results assume correct resident layouts, context words and entry
binding. The subsystem must supply a live readable object and pass the
address of the specified member. Other instruction sequences still
need independent register provenance and bounds for `fetched_read`.
Field permissions, relocation correctness and the rest of verifier
admission are separate obligations.

## Rules and mechanisms

The joined model in Core/Evolution.lean and Core/EvolutionRetention.lean uses
one running binding store for admission, object lifetimes and switch requests.
Core/EvolutionProgress.lean and Core/EvolutionEpisodes.lean add bounded private
work and whole request/response episodes over that same store.
Evolution.lean in this directory instantiates admission from the deployed scalar
family: own/peer obligations and complete instruction runs come from the
LLVM/ELF certificates, with the new representation invariant checked on current
data. Its running-system result retains the explicit native cold-transition
and ownership contracts. It does not extend that scalar certificate to arbitrary
operations-table code.

| Joined rule | Implementing code named above | Concrete obligation |
|---|---|---|
| Evolution.Step.admit | rt_component_version_load; effects/scalar.py and scalar_certificate.h; ordinary verifier admission | The deployed scalar body certificates are checked. Other bodies need their own current-state and own/peer certificates. |
| Evolution.Step.operate, ObjectPatch | operations.c creation-time selection and final release; original Linux ownership transfers | The admitted object transition must describe every concrete escaped reference and initialized representation. Object-only changes cannot publish a process/global factory. |
| Evolution.Step.switching, publication_available | entry_prepare, entry_lock, entry_switch and bpf_entry_link_update; rt_component_version_update | Preparation and publication use the actual running selection; concrete failure/poison and boundary/lease behavior remain the stated native contract. |
| Evolution.atomic, factory_change_is_commit | Existing entry/table store and private preparation journal | This is a derived proof view of the common store, not another runtime table or a binding-identity test. |
| ResidencyStep.keep/load/retire, captured_retention | Program/map references, retained controller handles, object-owned operation maps and entry_retire_work | A held saved generation cannot be retired. Stack quiescence alone cannot justify reclaiming a checkpoint's code. |
| return_after_evolution, abort_available | rt_component_version_update with retained old version; private preparation cleanup and the existing inverse journal | Return requires affected boundaries and released dependency leases; only touched keys restore saved values. Current objects and data survive. |
| preparation_completes, work_bound | entry_prepare and the component library's cold entry/table preparation loops, followed by bpf_entry_link_update and completion | Counts refer to model controller transitions per episode, not native instructions, syscalls or wall-clock time. Running calls gain no counter. |
| complete_return, complete_abort | retained version handles, private preparation, inverse journal publication or pre-publication cleanup, then response to the caller | Fresh invocation through response is constructed; required entries are proved runnable at every return step. Boundaries and dependency release still govern successful publication. |

Evolving.certified_complete_return specializes the complete episode to the
deployed scalar certificate family. It discharges the initial body contracts;
it retains the same native extraction/JIT and cold protocol assumptions.

| Lean rule or definition | eBPFOS source and mechanism | What remains to connect |
|---|---|---|
| `Component`, `Version`, `Provider`, entry footprint | [components.py](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/components.py), `Components.open/get`, reads component records; [component_link/link.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/component_link/link.cpp), `ComponentPlan`, resolves imports and type versions; [component_version.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.c) opens and loads members. | Complete source/inline/indirect-call closure is an obligation, not a consequence of grouping. Catalog fields are not a mechanized completeness certificate; `Components` only reads them. |
| `Scope.global`, `Scoped`, `scope_isolation` | [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), `entry_lock`, `entry_ownership`, `entry_switch`; [operations.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/operations.c), `bpf_operations_global_prepare`. | Show that every concrete patch is in its declared logical scope and enumerate all aliases of a physical binding. |
| `Scope.process`, `Step.begin`, `Step.finish` | [views.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/views.c), `ebpfos_task_view_resume`, changes syscall selection at return to user mode; cgroup selection retains the chosen view. | The model uses a fully resolved scope table. Nearest-ancestor cgroups, nested scopes, fork/exec and interrupts need a refinement proof. Syscall support does not cover every entry kind in the calculus. |
| `Scope.object`, `ObjectBound` | [operations.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/operations.c), `ebpfos_operations_reserve`, `ebpfos_operations_resolve`, `ebpfos_operations_owner_put`, `ebpfos_file_view_open/free`, retain creation-time selection and the bound map. | The object extension proves creation, reference transfer, destruction and generation draining for its logical ownership model. A concrete refinement must establish that every allocation/delegation path maintains that ownership and immutable selection. |
| `Command`, `execute`, `Step.action` | [verifier.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/verifier.c), `check_component_field_authority` and typed memory checks; compiled bodies perform the source loads/stores directly. | Connect machine addresses, typed pointer/lifetime facts and source function identities to the abstract address and body relation. The model does not prove memory safety or source lowering. |
| `Step.publish`, `applyPatch`, `undoPatch` | [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), `entry_tables_apply`, `entry_tables_publish`, `entry_tables_undo`, `entry_apply`, `entry_switch`, `bpf_entry_link_update`; [operations.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/operations.c), `bpf_operations_global_publish/undo`. | Atomicity and inverse laws of the machine-code/table transactions need a refinement argument. Failed inverse application can poison the concrete journal; Lean's exact-recovery result assumes a successful valid inverse. |
| `Step.retire`, `Unreferenced` | [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), `entry_quiescent`, `entry_retire_work`, `entry_release_work`; [function_lifetime.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_lifetime.h), `ebpfos_code_quiescent`, scans running/sleeping/interrupted frames after grace periods. | Establish that every reachable code/data reference is covered. The proof's stack map is ghost state, not a proposed per-call counter. |
| `RegistryStep.begin`, `iterate`, `activate`, `ResolutionMatches` | `ComponentPlan` in [component_link/link.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/component_link/link.cpp) checks dependency/type resolutions; `bpf_entry_link_update` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) prepares before locking and compares expected programs/tables under `entry_lock`. | These are partial counterparts. An expected-target comparison is not a general validation of every callee/type dependency captured during preparation. The full scoped dependency lease registry is open in the implementation. |
| `RegistryStep.leave`, `remove`, `abort`, `publish`, `DependentsGone` | `entry_release_work` restores bindings and waits before freeing; retained generations preserve executable ownership. The entry/table journal provides rollback. | General dependent-before-provider withdrawal, including callbacks, shared helpers and every recorded registration, is not established by an address ownership lock. |
| `Episode.own`, `Episode.other`, `episode_recovery` | Saved entry generations and `bpf_operations_global_update.before/after` provide inverse material; `entry_ownership` excludes overlapping journals. | Prove complete effect enumeration and either disjointness or the required inverse/foreign-effect commutation. No theorem here assumes ordinary heap writes are rolled back. |
| `SystemStep.thread`, `link`, `lifecycle` | The code above shares entry/table selection between cold publication and thread entry. | The coupled Lean system is proved; a source-to-system simulation of the runtime remains open. |
| `PhysicalStep.ordinary`, `direct_memory` | Standard field relocation uses [libbpf.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/tools/lib/bpf/libbpf.c); the compiler retains direct memory operations. | Relate actual CO-RE/native relocation and decoded field offsets to the model's address bijection. |
| `PhysicalStep.epoch`, `migrate` | [function_entry_epoch.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entry_epoch.h), `entry_epoch_apply`, `entry_epoch_update`, `entry_epoch_undo`, implements a stopped private native population transaction. | The concrete path is a staged native fixture, not the general verified BTF migration generator. NMI users and the transaction's own code are excluded by its source contract. Complete populations, general shared layouts and first-access migration are open. |
| `EvolutionMemory.Format`, `direct_memory`, `running_memory`, `action_result`, `Step.running`, `realize_history` | Normal LLVM field instructions and [libbpf.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/tools/lib/bpf/libbpf.c) CO-RE relocations supply direct field accesses; [version_pass.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/version_pass.cpp) and [typed_migration.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/typed_migration.cpp) describe retained-field transfer. | Relate concrete offsets, aliases and pointer values to the embedding. Arbitrary format functions are not claimed compilable without an address/offset certificate. `Memory.certified_after_transfer` covers the exported no-access scalar leaves only. |
| `EvolutionMemory.Step.epoch/privateWrite`, `private_default`, `migration_future`, `composition/infinite_composition` | `entry_epoch_apply/update/undo` in [function_entry_epoch.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entry_epoch.h) is the cold stopped-population counterpart; direct field stores remain normal LLVM/BPF instructions. | Establish global population coverage, matching relocated code and scalar/default correspondence. Hidden implementation-field writes may not erase source operation observations. The joined proof is not a concrete arbitrary migration-generator certificate. |
| `EvolutionMemory.complete_return`, `representation_return`, `AvailableStep` | `entry_prepare`, saved generations, `entry_switch` and `entry_tables_apply/undo` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) restore bindings; `entry_epoch_apply/update/undo` supplies a single cold transfer transaction. | A delayed representation return must convert current retained values; an earlier transaction snapshot is insufficient after subsequent writes. The general current-data conversion and matching compiled-artifact retention still need concrete certificates. The epoch's single model transition bounds neither copy work nor population size. |

## Read-only byte results

[`SafeResults.lean`](SafeResults.lean) checks the byte range a local
function promises to return. A pointer result needs a single positive
size below 2²⁹. Each annotated return must have at least one possible
source. Every source must cover the promised span, including alternatives
the caller may never observe.

A component cannot use its own declaration to supply a missing external
body. Permission to call a resident function establishes no result
contract here. `ReadOnly.forward_provider` checks each forwarding alternative
against the resolved call in the returning function. Under call admission,
a verified wrapper must get that result from another verified member.
`verified_providers` extends this fact to every supplier along a finite
return chain, for both direct and resolved indirect calls.

For example, a callee can return eight bytes starting four bytes into a
twelve-byte array. A wrapper that advances another four bytes may return
four bytes. It cannot promise five, or claim kernel lifetime for a result
whose immediate supplier promises only program lifetime. This restriction
holds even if the underlying bytes happen to reside in the kernel.

`ReadOnly.origin` follows a finite chain of producing calls to the same
storage slot and adds the offsets. `reached_result` connects that result to
an admitted call and proves the address is nonzero without wrapping.
`load_frame` gives the existing aligned word reader a borrow limited to the
declared range and proves that its instruction preserves memory. The
result carries no write grant.

`ReadOnly.RecordResult.checkRecord` checks the physical words of a
native record separately. Each register has its own declared size and
return sources. `RecordResult.word_origin` proves that every provider
in a forwarding chain returns that register and the promised bytes fit
a kernel scalar region. A valid R0 cannot compensate for a missing or
short R3. A hidden result buffer supplies neither register. This proof
covers forwarding in the same register. It assumes the physical layout
and source mapping, and leaves writes to hidden buffers to the caller.

`RecordResult.callerSpan` projects one physical word at its returned
address into a read-only buffer with no write type. A missing register
or summary provides no span. For a checked return,
`RecordResult.caller_accepts_iff` characterizes the next call's buffer
check. The count interval must be ordered, fit that register's declared
size and satisfy the callee's scalar bounds. A write demand always
fails, even if the other register points into the same storage region.

`ReadOnly.Nullable.checkResults` uses the same return sites and source
chains for null-only and nullable typed results. Every alternative must
produce a known zero or the base of a permanent object of the declared
core type. Equal address bits in an ordinary scalar do not establish
object identity. A wrapper can forward a null-only result as nullable.
It cannot narrow a nullable declaration to null-only or change the type.

`Nullable.origin` proves that a finite chain starting in a verified
member retains zero displacement and uses verified providers under call
admission. After a nonzero address check, `Nullable.guarded` identifies
the permanent base. Its read-only buffer projection cannot meet a write
demand or carry a shared field grant. Pointer prototype checks, unique
core type resolution, actual storage lifetime and readable field bounds
remain independent obligations.

`ReadOnly.AddressTest.check` takes the complete list of uses of one
converted pointer. The source must use integral 64-bit addresses. Each
use must compare the full word with zero for equality or inequality.
`check_iff` proves the converse for nonempty lists and widths at most
64, considering every possible address. At width `w < 64`, zero and
the nonzero address `2^w` yield the same word. Wider conversions fall
outside this characterization.

For two integral addresses, `AddressTest.paired_iff` characterizes
a single comparison after an ordinary bitwise OR. Both addresses have
already been evaluated. `split_pair` turns equality with zero into
two equalities joined by AND, and inequality into two inequalities
joined by OR. This assumes both conversions feed only the OR and the
combined word feeds only that comparison. It does not check the use
graph or justify skipping either evaluation.

`possible_iff` describes the information in the combined result.
When the OR is nonzero, every value of the left address is possible
if the right address is unconstrained. When the OR is zero, both
addresses are zero. With independent evidence that the other address
is zero on the nonzero branch, `recover_test` supplies the individual
observation needed by `classify_choice` or `borrow`.

For a checked nullable result, `AddressTest.classify` identifies the
selected source as scalar zero or a permanent object of the declared
type. For an argument-relative result, `AddressTest.borrow` uses the
nonzero branch to recover the readable suffix of the original borrow.
The comparison must observe the selected result itself. Accurate use
enumeration, the target representation and complete return alternatives
are assumptions. The comparison supplies no storage lifetime or extent.

`AddressTest.owners_exact` follows the incoming edges of a pointer
choice. The discovered owners are exactly those reachable by a finite
selection, including paths that revisit the same join. Repeated inputs
and shared subgraphs need no acyclicity assumption. The graph must
represent every alternative and pass the selected pointer unchanged.

`AddressTest.choice_iff` requires a valid common declaration and at least
one reachable producer. All possible producers must be verified, with
a matching declaration or a null-only result. A cycle with no path to
a producer supplies no evidence. This does not prove termination.
`AddressTest.classify_choice` applies the comparison to the selected
return and preserves the verified status of its full provider chain.

`AddressTest.inferChoice` combines verified producer declarations
without consulting the caller's request. Null-only returns can join a
typed return. Distinct core types, missing declarations and unverified
producers cause inference to fail. An all-null choice stays null-only
even when a caller accepts a nullable pointer.

`infer_exact` proves that a declaration is inferred exactly when every
producer permits it and at least one supplies it. By `infer_congr`,
rewriting the joins or changing an unreachable declaration preserves
inference if the reachable producer set, verification status and decoded
claims agree. Return bodies and actual storage still need validation.

`ReadOnly.Relative.validate` checks a result declared relative to a pointer
argument. It requires a single declaration with an in-range argument
index. Both arms of a branch must return that argument at the declared
byte offset or return null when permitted. It sums fixed displacements
before machine arithmetic can wrap. Even arguments with equal addresses
have distinct indices.

`Relative.exact_result` relates the check to each possible return.
`result_borrow` requires a null guard for an optional result and restricts
the readable suffix to the caller's original range. `forwarded_read`
composes this rule with a checked chain of read-only results. A wrapper
that returns four bytes into an eight-byte view leaves room for one
four-byte load, even if the original allocation was larger.

These statements assume the true argument count, pointer inputs and all
return alternatives are represented. They cover input references, null,
branches and fixed nonnegative byte additions. They do not infer a
caller borrow from a declaration or predict kernel admission.

For stack pointers, `ReadOnly.Stack.path_iff` characterizes a nonempty
chain of wrappers forwarding the same result. Stack slots come from
the actual arguments. Every selected slot must supply a known pointer
to the same frame, and its signed displacement must reach the same byte.
That byte must belong to a frame already live before the outer call.
A wrapper may borrow its own local in a nested call but cannot forward
that local to its caller. `Stack.displacement_iff` shows that changing
only the declared displacement at any depth breaks a successful check
unless the new displacement equals the original one.

`Stack.result_extent` relates the signed offset from the frame top to the
64-bit address counted from the allocation base. A read at a nonnegative
displacement fits exactly when the offset plus displacement plus width
is at most zero. A result at offset −1 allows one byte there, but even
a byte read 128 bytes later falls outside the frame. For a word read,
`Stack.result_borrow` also requires alignment, room for the whole view
and independent evidence that its bytes are readable. Frame sizes and
identities, the tracking limit, decoded arguments and the actual returned
pointer are inputs. Two slots with identical stack pointers are
indistinguishable in this address check.

For a stack-passed argument, `Stack.recover` uses byte tags and the saved
pointer at an offset in the outgoing argument area. `Stack.spill_source`
shows that a recovered pointer used in a successful chain must have all
eight spill tags and an aligned slot fitting both argument areas. The
signed result displacement applies to the saved pointer.

`Stack.last_spill_iff` relates forward byte tracking from an empty area
to the last store touching the slot. That store must save a known
pointer at the aligned slot start and cover exactly eight bytes.
A two-byte store starting just before the slot invalidates the old
pointer even though it changes only one byte inside the slot.

At a branch join, `Stack.recover_merge_iff` requires both paths to
supply the same frame and offset. A full store after the join can
restore agreement. `Stack.merge_suffix_iff` permits checking the
common suffix once even when the argument bounds differ.

`Stack.Flow.replay_iff` extends this to any finite nesting of branches.
Checking each shared suffix once gives the same recoverable pointers
as replaying every path independently. An empty branch contributes
a path, so it cannot silently drop a missing spill.
`Stack.Flow.failure_iff` gives a witness for rejection. At least one
path lacks a usable pointer or two paths give different results.

`Stack.merged_spill_source` traces the selected argument of a successful
return chain to a complete spill of the same pointer on every path.
The proof assumes correct argument areas, pointer classification
and complete decoded store sequences, including all incoming paths.
It does not infer the control-flow graph or check store permission.

`Stack.Flow.read_spill` connects recovery to the eight little-endian
bytes read from memory after a concrete sequence of writes. The
initial bytes are arbitrary. An ordinary one-byte store invalidates
the spill even if it writes back exactly the original byte.
`Stack.loaded_borrow` adds the wrapper's signed displacement to the
loaded word and derives the caller's bounded read from that address.
Given that address and borrow, `Stack.load_after_spills` executes the
certified reader on memory after the argument writes. If every write
misses the selected four bytes, the reader returns their original
value. Writes to adjacent fields are allowed. Recovering the pointer
alone does not establish that the field contents stayed unchanged.

This requires a complete ordered trace of writes at nonwrapping
addresses, correct frame tops and accurate bytes for classified
pointer stores. Mapping, lifetime and readability remain premises.
The result does not cover concurrent modification of the slot.

The [borrowed stack check](https://github.com/eunomia-bpf/ebpfos-linux/blob/c56e321c9e33bd1837dc4ae9a57979904ff190c6/kernel/bpf/verifier.c#L14207),
the [independent exit check](https://github.com/eunomia-bpf/ebpfos-linux/blob/c56e321c9e33bd1837dc4ae9a57979904ff190c6/kernel/bpf/verifier.c#L23557)
and the [result cases](../../../runtime/tests/test_readonly_result_kvm.py)
are separate implementation evidence. The proof assumes correct pointer
prototype and tag decoding, complete return origins, resolved calls and
accurate storage and lifetime facts. The storage proof covers read-only,
readable, unmanaged arrays and resident scalar regions with fixed
nonnegative offsets. It does not establish termination, general pointer provenance
or equivalence with the kernel checks.

## Local composition, rollback and trust

`Progress.lean`, `certified_fair_response` and `certified_trace_response`, specialize the observed-response
theorem using the exported scalar family's checked body certificates. It keeps
the joined invariant and fixed-operation guarantees alongside a response under
explicit fair scheduling. It does not obtain native controller termination,
scheduling gaps or Linux timing from the verifier or scalar instruction proof.
The latter theorem accepts only the actual machine/event stream and derives
the response annotation and per-step work classification.

| Lean rule or obligation | Implementing code or present counterpart | Undischarged premise |
|---|---|---|
| `AdmissionStep.load`, resident targets | `rt_component_version_load` in [component_version.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.c) loads through `bpf_object__load_skeleton`; `entry_prepare` acquires program references with `bpf_prog_get`. | Successful load supplies verifier admission, not the new representation invariant or a source refinement proof. |
| `TwoVersionObligations`, `AdmissionStep.admit` | [contract.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/contract.cpp), `effects::compare` and `differential::identicalUnit`, compares summaries and identical units. | No exported Lean witness currently proves arbitrary own/peer representation preservation, enabledness and observation-preserving commutation for a changed body. These general bodies remain outside the checked scalar instance. |
| `CapabilityStep.capture/release`, `ProtectedCode` | `entry_prepare` and `entry_set.programs` retain references; `entry_retire_work` and `entry_free` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) release generations. | The original population is specially retained while active slot 1 runs. Inactive later generations can be reclaimed after quiescence. Arbitrary historical return needs explicit retained generation ownership; it cannot be inferred from a stack scan. |
| `retained_system_return`, runnable return | `entry_switch`, `entry_tables_apply/undo`, expected programs in `bpf_entry_link_update`, and `bpf_operations_global_publish/undo`. | Full dependency leases, a complete retained target configuration and inverse success must hold. A released generation is outside this availability theorem. |
| `ControllerStep.prepare/commit/abort`, `switch_linearizability` | `entry_prepare` constructs privately; `entry_lock`, `entry_switch` and table publication serialize installation. | A refinement from concrete failure/poison paths and asynchronous retirement to the staged controller is open. The bound assumes scheduled controller work after boundaries; it promises no wall-clock bound for arbitrary kernel waits. |
| `FairProgress.WeaklyFair/BoundedTurns`, `Evolution.EpisodeStep`, `fair_completion/bounded_completion`, `Response.fair_response/bounded_response` | `entry_prepare`, `bpf_entry_link_update`, `entry_switch`, private journal cleanup and response in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), reached through [component_version.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.c), are the controller counterparts; original operations continue in their own contexts. | Native controller steps must finish and receive productive turns. Fair CPU scheduling alone proves neither fact for blocked code. No Linux scheduling-gap bound is asserted. Actual private abort/response and commit refinement still need the cold-transition contract; completion may abort. |
| `Response.Watch`, `completed_step`, `actual_step`, `unfair_stutter` | Existing invocation/response history and entry-journal outcomes supply observations; later `bpf_entry_link_update` calls may reuse controller identifiers. The watch is ghost proof data with no kernel storage or call-path action. | A concrete liveness bridge must preserve productive progress and the stated scheduling assumptions; the forward safety bridge alone is insufficient. The starvation counterexample shows why static safety is not unconditional response liveness. |
| `Response.RequestWork`, `switch_partition`, `actual_partition`, `productive_iff` | `entry_prepare`, `entry_switch`, private journal cleanup and the return from `bpf_entry_link_update` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) supply the cold request phases. Other operations use their original paths. | The classification is proved for every actual model step, without a classifier premise. Relating native cold states/steps to those phases is still the instance transition contract. |
| `Response.observe_run/observe_equivalence/observation_unique`, `seen_iff`, `trace_fair_response/trace_bounded_response`, `suffix_fair_response/suffix_bounded_response`, `invocation_fair_response/invocation_bounded_response` | Invocation and return of `bpf_entry_link_update`, reached from [component_version.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.c), identify each episode by its position in the history. The observation is derived from that history, with no kernel flag, generation guard or per-operation work. | Productive native steps must terminate and satisfy the explicit per-episode scheduling premise. Ordinary safety simulation alone supplies neither. Reuse does not inherit fairness from an earlier completed episode. |
| `EvolutionTrust.fair_composition`, `checked_later`, `promotion_not_productive`, `admission_not_productive` | `bpf_entry_link_update` and the journal phases in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) run while `bpf_prog_load` in [syscall.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/syscall.c) admits other programs. Tier promotion is proof metadata and has no kernel action. | Admitted local certificates and productive request scheduling remain required. Loading or proving other code cannot count as progressing the pending request. |
| `HiddenProgress.rank/fair_completion/bounded_completion`, `EvolutionTrust.PrivateProgress`, `fair_endpoint/bounded_endpoint`, `MixedTrust.certified_implementation_response` | Private journal construction in `entry_prepare`, publication in `entry_switch`, cleanup and return in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), called by [component_version.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.c), are the corresponding cold steps. Scalar source/ISA certificates still come from [scalar_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/scalar_certificate.h). | Supply actual native simulation/safety, bounded private work, stability between abstract advances, strict productive decrease and implementation scheduling. None follows from verifier load alone. The one-private-step plugin model supplies no numeric bound for native kernel loops or waits. Measures are ghost proof data and add no kernel counter, guard or ordinary-call work. |
| `Channels.Format/Compatible`, `WellFormed.pairs`, `Step.admit`, `Queued.retained_field_contract/queued_history` | Source field accesses and source write authority in [contract.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/contract.cpp), plus typed object/callback fields checked by [verifier.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/verifier.c), are the retained-field counterparts. `entry_prepare` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) checks a cold publication. | `Queued.lean` proves a resource interpretation with a stable retained field, not a kernel encoder/decoder export. Types and write authority alone do not prove logical format compatibility. A general all-retained-format semantic checker and actual queue/compiler bridge remain open. |
| `Channels.Step.send/receive`, `queued_value`, `reference_step/live_step`, `composition/trace_equivalence/infinite_composition` | `queue_work_on` and `process_one_work` in [workqueue.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/workqueue.c) supply ordinary asynchronous ownership/callback operations; immutable object method tables and native fields carry their original data. | Relate concrete queue ownership, allocation, callback selection and field reads to this resource model. No per-message decoder guard is inserted. Provenance/logical values are ghost history, not a required wire tag. The queued-resource proof does not certify every native workqueue user. |
| `Channels.Step.stop/forget`, `history_reader_retained`, `delivery_after_history` | Producer shutdown and `__flush_workqueue` in [workqueue.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/workqueue.c), generation references acquired by `entry_prepare` and released by `entry_retire_work/entry_free` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), are the cold retention/draining counterparts. | Stopping code is not proof that its queued format is absent. Retain its semantic contract until its messages drain, and keep the old receiver runnable for held rollback. Current concrete ownership/format correspondence still needs a bridge. Available model delivery implies no scheduling or network latency bound. |
| `Bytes.read/write/record_compatible`, `FieldReader.Certificate/instruction_refines/source_refinement`, `FieldRecords.reader_certificate/compiled_decoder/byte_contract_and_code` | [field_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/field_certificate.h), selected by `--lean-field` in [contract.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/contract.cpp), checks an entire aligned ordinary i32 load/return LLVM definition, constant argument-derived layout offset and full bpfel ELF function. [scalar.py](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/scalar.py) invokes Lean before returning the certificate. | Restricted class: first pointer argument, one load, i32 return or i64 zero extension, nonnegative constant signed-16-bit offset, no volatile/atomic operation or other effect. LLVM parsing/ELF extraction, frontend, actual caller memory/lifetime and upstream JIT remain trusted interfaces; no arbitrary body/encoder proof is claimed. |
| `FieldReader.Borrow/access_readable/read_noninterference`, `local_certificates/compiled_read` | Ordinary global argument checking and `arg:nonnull`/BTF-sized memory in [btf.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/btf.c) and [verifier.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/verifier.c) provide the memory contract. Original field loads are compiled by LLVM and JITted by [bpf_jit_comp.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/arch/x86/net/bpf_jit_comp.c). | Prove all four bytes readable/visible, valid alignment and stable pointer lifetime; resolve the original call argument. The function-local environment projection must not erase foreign I/O in a whole-system bridge. Read-only certificates give no extra scope authority. |
| `FieldRecords.compiled_private/private_is_not_public`, generated `FieldKey32/FieldKey64/FieldPrivate32` | [field_readers.c](../Examples/field_readers.c) contains the same original C bodies for native execution and [field_readers.bpf.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/field_readers.bpf.c); [field_readers_check.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/field_readers_check.c) uses standard verified load/JIT calls and native comparisons. | A safe, correctly translated private-field query still fails the public-key decoder contract. The load anchors' map lookup/NULL handling is test setup, never inserted into reader bodies or patched into Linux. Native JIT comparisons are finite evidence, not a JIT/ABI or general queue proof. |
| `transfer_trace`, `private_field_history` | [version_pass.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/version_pass.cpp), [typed_migration.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/typed_migration.cpp), and `entry_epoch_apply/update/undo` in [function_entry_epoch.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entry_epoch.h). | The generated converter's behavior and complete object population have no supplied Lean simulation. The general field-addition theorem is a model instance, not a certificate for every generator output. |
| `MixedEvidence`, `ExecutionBridge`, `verified_tier_end_to_end` | [verifier.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/verifier.c) checks bytecode; [component_link/link.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/component_link/link.cpp) resolves ABIs and removes stale native-body optimization attributes; the normal LLVM compiler and upstream JIT execute it. | The scalar instruction/source bridge is checked; a bridge for arbitrary kernel bodies remains open. Finite differential effects and a successful verifier load do not establish universal functional refinement. Native surrounding code must preserve the same memory/lifetime and shared-state contracts. |
| `LocalTrust.Checked`, `Evidence`, `extend_evidence`, `promotion`, `EvolutionTrust.Step.admit/promote`, `history_checked`, `composition/infinite_composition`, `verified_end_to_end` | `bpf_prog_load` and `bpf_prog_get_info_by_fd` in [syscall.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/syscall.c) record verified/trusted/native loading; `--lean-scalar` in [effects/contract.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/contract.cpp) and [scalar_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/scalar_certificate.h) supply checked source/instruction proofs for the selected leaves. | A kernel tier records the admission route, not a semantic own/peer proof. `MixedTrust.checked_contracts` derives the restricted leaf obligations; native writer contracts and effect pairs with native peers stay explicit. Promotion is a ghost proof change, not a claim that the kernel retags a loaded program. No general changed-body local-certificate checker or whole-kernel execution bridge is asserted. |
| `EvolutionTrust.complete_return/complete_abort`, `AvailableStep.tiers/members` | `entry_prepare`, retained program references, `bpf_entry_link_update`, `entry_switch` and `entry_tables_apply/undo` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), called by [component_version.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.c), prepare and restore code selections. | The mathematical episode keeps current proof evidence and admitted code; its inverse restores bindings, not a former proof tier. Native cold-transition, lease, compiler and lifetime correspondence still needs the contracts above. Its bound counts model transitions only. |

## Static premises and their checks

[`SafeFrames.lean`](SafeFrames.lean) covers the B2 profile with no resource
transfers between frames. Each nested RCU reader and each reference has a
separate token, even on the same object. The context check alone permits a
declared transfer. `B2.balanced` requires identical entry and exit tokens for
each function. Combined with the existing continuity check, it also rules
out dropping a borrowed token and reacquiring it before return.

Given a checked, admitted program, a typed machine at a verified location
with matched frames and sound native effects, `B2.reached_frames` protects
every suspended caller's tokens and gives a lower bound on the current
depth of each resource kind. `B2.release_local` proves that an explicit
release consumes a held token absent at frame entry and from every saved
caller. `B2.release_above_entry` shows that the active depth of that kind
strictly exceeds both the current frame's entry depth and the depth saved
by each caller. For example, a callback inheriting two RCU readers may
release a third reader it acquires, but cannot release again at depth two.
`B2.depth_after_release` counts exactly one fewer token of the released
kind and leaves every other count unchanged.
`B2.return_exact` restores the exact entry tokens at every return,
including the outermost one. Pairing operations must be represented by
explicit primitives. Token assignment and the behavior inside opaque calls
remain assumptions. Intentional ownership transfers are outside this profile.

`B2.reference_origin` traces any held reference back through a finite
execution to a reference to the same object at the start. A retain may
use a new token only if its parent is live and names that object.
`B2.reference_objects` proves the converse from a verified local entry.
The original tokens remain protected even while the entry is suspended,
so the set of referenced objects stays fixed as individual counts change.
This result covers same-object retains. A lookup that produces a first
reference to a different object requires a separate contract.

When two retains name the same object, depth alone cannot identify which
one survived a partial release. `B2.Follows` records each executed source
PC in order. Erasing the list gives exactly the original finite executions
(`B2.follows_iff`). `B2.token_replay` recovers the held bit of each lock,
reader or reference token from its last acquisition or release, falling
back to the initial bit if neither occurred. Interrupt save slots use
separate stack operations and are outside this replay.

`B2.token_pairs` checks the whole history of a slot. Count a token
held at the start as an initial acquisition. The resulting sequence is
a list of acquisition and release pairs, with one final acquisition
exactly when the token remains held. This applies even when a loop
reuses a slot at the same instruction. At a return, `B2.return_pairs`
gives complete pairs for a slot absent both at the start of the path
and in the returning function's entry contract. The sequence is per
token, so two references to one object can be released in either order.

`B2.Counted.conservation` groups slots by object and resource kind
under a fixed mapping from names to identities. For any typed path,
the initial count plus acquisitions equals the final count plus
releases. A retain contributes only its new slot. The mapping may
give two names the same identity and must reflect the resident objects
for the counts to describe them. Interrupt save slots are excluded.

`B2.Counted.frame_balance` combines this equation with inheritance.
Starting at a verified local entry, acquisitions cover all releases
in every finite prefix, even inside nested calls. At the outermost
return, acquisitions and releases match for each group. These results
assume checked, balanced functions and sound native effects.

`B2.Counted.replay_eq` characterizes a bounded counter for a single
object and kind. Replay starts with the actual number of held slots.
It returns the final count exactly when every visited state fits the
limit. This includes the starting state on an empty path and the state
after the last change. For example, retaining twice from one reference
and then dropping both needs capacity three even though it returns one.

`B2.Counted.Capacity` summarizes one segment by three counts. It needs
at least `need` holdings and `spare` free slots at entry. Starting at
the minimum leaves `finish` holdings. Any additional entry holdings
increase the final count by the same amount. A release followed by
an acquisition needs one holding and no free slot. Reversing the two
needs one free slot and no initial holding.

`summarize_append` and `join_assoc` allow summaries to be combined in
execution order with any grouping. `apply_eq` proves the same result
as replay for every starting count and limit, including rejection.
For a typed path, `path_iff` identifies the least sufficient limit
as the initial count plus `spare`. This describes the given path only.

`Capacity.relocated` preserves the order of changes across all slots
of an object and kind under a checked translation. Individual token
histories alone cannot distinguish releasing one reference before
retaining another from performing the same operations in reverse.
With a checked inverse on a closed region, `Capacity.rollback_iff`
joins the original prefix summary with the replacement's continuation
summary. The resulting capacity covers exactly the restored path,
including the pause and the last state. Both snapshots use the same
resource table and resident mapping. The result does not establish
that the replacement's own state annotations are valid.

`B2.Counted.replay_checked` gives a sufficient static check. It counts
simultaneous holdings at every node, so slots used at disjoint times
can share capacity. An unreachable node can make the check conservative.
The bound covers tracked holdings only. Other owners and changes inside
opaque calls are outside the count.

`Counted.suffices_iff` relates replay of every finite prefix to the
holdings at every reachable state. `Counted.checkRegion` restricts the
capacity check to one entry or pause. The region must contain its
current instruction and every saved return address. It must include
all branch destinations, local callees and continuations. The whole
program still needs to pass context typing and frame balance checks.

For example, a caller holding one reference can reach a count of two
during a nested call. A separate entry with three references does
not raise the first caller's requirement. `region_suffices` proves
the upper bound without requiring every node to be reachable.
`region_minimum` also takes a path reaching the proposed count. This
witness proves that the bound is exact across all finite prefixes
from the given state, even if the peak occurs inside a callee.

`B2.inherited_history` starts at a verified local entry and follows
any finite prefix, including calls made while the entry is suspended.
For each ordinary token already held on entry, the list of changes is
empty. A callback can acquire and release its own RCU reader. Releasing
an inherited reader and reacquiring it would restore the depth but
leave two changes in the inherited slot. The proof assumes a resolved
callback body and a consistent mapping of nested readers to tokens.

For an initially empty reference slot still held at the end,
`B2.outstanding_retain` locates its retain on the path and proves there
was no subsequent release or reuse. `B2.return_releases` finds a release
of the exact token on any path from a held state to a return whose entry
lacked it. `B2.mutex_reacquired` shows that from any state where a mutex
is absent, a path to its unlock must first acquire that same mutex. In
the example, acquiring B after releasing A restores the depth to one
but cannot justify a second unlock of A. The owner must map native
arguments to tokens consistently, including aliases of the same lock.

For exclusive locks, `B2.Locks.checkKeys` checks the token table
against a resident mapping from names to lock identities. Each mutex,
spin lock and IRQ-shared spin lock must resolve. Two slots cannot
identify the same lock, even under different names or kinds. Nested
RCU readers and references to one object keep separate tokens.

`checkSites` compares the projected lock changes with an independent
list in instruction order. Each entry gives an identity, kind and
direction, or records no lock change. `site_binding` gives a unique
token for each observed change. `change_eq` connects all sites for
one identity to the token history, including repeated visits.
`Locks.pairs` then gives alternating acquisitions and releases, and
`Locks.inherited` excludes changes to inherited locks in nested calls.

These checks require accurate resident identities and complete site
facts for this snapshot. They do not resolve pointers or expose
operations inside opaque native calls. Context typing still checks
which primitive is legal for each resource kind.

[`SafeCalls.lean`](SafeCalls.lean) uses the existing context machine for
one fixed component and kernel. `Admitted` requires every call from a
verified member to enter the exact verified local body or use a resident
kernel contract. The latter follows the registered and primitive cases in
[`safe_unverified_target`](https://github.com/eunomia-bpf/ebpfos-linux/blob/a8014245a3b10b26029ad42ad29bcc50dffe0574/kernel/bpf/verifier.c#L6015).
A registered target needs permission for this program and, for an indirect
call, the native ABI. A blocking contract requires a sleepable declaration.

[`SafeWarnings.lean`](SafeWarnings.lean) specializes this boundary to
`bpf_ebpfos_warn_once(u32 site)`. For one submitted entry, `scan` covers
every resolved call to that function in the program, including unreachable
nodes. The resident lookup must select one original site and ordinal
before considering the operand. A missing or ambiguous binding fails.
`reached` derives program permission and checks the actual calling context
even if the warning never returns. The original flags are `0x903`, the
record occupies 12 bytes and the warning returns without a message.

`Linked.policy` derives the ordinal from a complete decoded image.
A unique pair of defined start and stop symbols must match the section.
The table can contain at most 2^32 slots. Each slot keeps its position
even if the record has no eligible warning.
`Linked.approved_iff` requires one resident grant and exactly one matching
record in the entire table. A request cannot choose between duplicates.
`Linked.record_address` proves that the complete record fits in the linked
section and that dividing its byte offset by 12 recovers the operand.
`Linked.stale_after_prepend` rules out reuse of the old number after
inserting any nonempty prefix, for the same grant and original identity.
Extracting every slot and its immutable facts from the linked image
remains a premise.

`shared_once` uses a single bit per image ordinal across entries. Panic on a
first report stops the reporting context. A deferred request can already
have returned to its caller. For the 16-bit flags in
[`__report_bug` and `clear_once_table`](https://github.com/eunomia-bpf/ebpfos-linux/blob/cf2b92bf6c1c598949a2ee63002c3c61dc6e1ebb/lib/bug.c#L204-L390),
`Once.stable` proves that marking or clearing changes only bit 2.
`Once.mark_delivery` relates the updated flags to the shared once state.
After any serialized history, `Once.approved_delivery` gives the exact
word for an approved site, assuming the initial flags agree with the
linked records outside bit 2. A mark at the site suppresses later reports
until a full clear. Without either event the initial bit decides.
The word is `0x903` when fresh and `0x907` when suppressed. Both yield
taint code 9. This covers serialized updates to one fixed image.

For [deferred reporting](https://github.com/eunomia-bpf/ebpfos-linux/blob/cf2b92bf6c1c598949a2ee63002c3c61dc6e1ebb/lib/bug.c#L279-L354),
`Deferred.pending_iff` identifies exactly when the bitmap contains a site.
An enqueue that observed a clear DONE bit must follow the last take of
that site, if any. Multiple requests may share one pending bit.
`Deferred.validate` checks the [entry and ordinal grants](https://github.com/eunomia-bpf/ebpfos-linux/blob/cf2b92bf6c1c598949a2ee63002c3c61dc6e1ebb/kernel/bpf/verifier.c#L19283-L19337) on
the same resolved calls as `scan`. An entry may have several grants.
Each warning needs its own constant, a matching image record and the
same resolved entry at request and publication. This check does not
require the stronger inline binding used by `scan`.

`Deferred.published_take` derives the grant and eligible record for a
worker take from validated versions, including earlier versions whose
requests are still pending. Every request in the history must come
from a resolved call with that constant in a listed version. The image
and boot grants stay fixed. Function and operations-slot identities must
be resolved accurately and kept distinct. The ordinary program permission
check remains separate. The record supplies the eligibility premise for
`Once.approved_delivery`. The worker uses the flags at report time,
including intervening native reports and resets.

`Deferred.Worker.covered` accounts for the interval between setting a
fresh bit and submitting the work. The cursor marks the first ordinal
the current pass has yet to examine. A pending bit behind it requires
either a queued pass or an outstanding submission. A request arriving
just after a take can therefore require another pass. A repeated request
while the bit is still set creates no additional scheduling obligation.

Once all submissions have completed and no new requests arrive,
`Worker.drain` proves that the remaining visits and at most one queued
pass take each pending ordinal exactly once. For a table with `n` slots,
`Worker.budget` bounds this by `2 * n + 1` abstract steps, counting a
pass start and expanding the set-bit iterator into ordinal visits.
`Worker.published_drain` traces each take to an authorized source.
This assumes serialized bitmap operations, a single advancing worker
and the ability to queue another pass while one runs. The bound counts
neither elapsed time nor kernel instructions. It requires the worker
to keep advancing and says nothing about reports after a panic.

For a normal return, `Deferred.returning_request` ties the published
entry to a required root slot and derives the constant at the reached
instruction. It supplies a `Source` for that entry and ordinal. The
ordinary call check establishes permission for the program, while
`validate` establishes the entry grant. Neither check alone suffices.
This result needs no unique inline identity. It does require the
published destination to match the actual slot.

Both `Deferred.returning_request` and the inline rule's `returning_site`
preserve the resolved root, resource state and caller stack at the
instruction's successor. Given a complete list of writes to private
scalar cells, the heap remains well typed for the same live objects
and every protected cell retains its value.

The [candidate records](../../../experiments/v-verifier/resumable-warnings/analysis.md)
provide no authority. The argument decoder, exact target and signature,
successor, resident context policy and immutable image facts must be
accurate for this snapshot. The inline rule also requires the original
inline chain to be bound correctly.
The proof assumes sound native effects and serialized access to the
original once state. It does not establish reporting, taint, panic policy,
worker scheduling, concurrent implementation behavior or successful
kernel publication.

`Publication.violations` lists every failing call index in program order.
It checks each resolved target separately, including repeated calls to
the same function. `violation_iff` characterizes each reported index.
A missing function is reported even if the context check has yet to run.
For a context-checked program, `clean_iff` proves that the list is empty
exactly when `Admitted` holds.

`Publication.recheck` compares each replacement call with the decision
at the same index in the previous snapshot. The request records whether
a verified caller needs a decision, the resolved target and its tier.
Local targets also carry the owner of the entry node. External targets
carry the call form, sleep declaration and the target's resident contract.
A new index receives a fresh check.

Given a clean previous snapshot, `recheck_eq` proves equality with a
full check, including the order of failing indices, even when the code
and resident policy change together. If only policy changes,
`policy_violation_iff` identifies exactly the previously authorized
external calls that lose authorization. For two calls to one registered
target, withdrawing indirect ABI support affects only the indirect call.
Removing the contract, revoking program permission or newly classifying
the target as blocking can invalidate both calls.

`published_call` excludes trusted targets at every call depth for a new
execution starting at a verified entry in the context-checked replacement.
Each snapshot needs complete resolution and accurate resident contracts.
The new execution uses the checked snapshot throughout. Live stack
migration, context checks and B1 blocking checks remain separate obligations.

A clean call scan alone can be vacuous. Demoting every caller to
`trusted` leaves no verified calls to check. `Publication.checkRoots`
takes the required entry slots, their input and return contexts and
the resource layout from resident policy. Every slot must resolve to
a verified local function that owns its entry node. Its index may change
as long as the binding meets those requirements.

`published_root` derives a typed start for each required slot. Every
finite execution from that start stays in verified scope and excludes
trusted call targets. While a nested call runs, the oldest saved
continuation identifies the root. At an empty-stack return the active
owner is again that root. With sound native effects the returned state
matches the resident postcondition. The proof assumes the required list
is complete and the resolved bindings are the ones actually invoked.
It does not prove termination or authorize switching a running stack.

For a proposed continuation, `Publication.checkResume` checks the
current instruction and its resource state, then follows every saved
return to the required root. Each frame must name a verified local
callee and a matching call with that return position in the replacement
program. The context check at that call supplies the expected state at
the return position. Redirecting a call from one verified function to
another can invalidate a saved frame even if both have identical
contracts and the new call and entry checks pass.

`published_resume` proves that execution from an accepted state stays
in verified scope, excludes trusted targets and returns to the resolved
root if the stack empties at a return. Sound native effects give the
root's return state and let `resume_preserved` revalidate later pauses.
A saved call can match an unreachable instruction. For example, a
replacement might return at entry and leave the old call in a dead
block. The stack check alone would still find the call.

[Trace replay](SafeFrames.lean) gives a sufficient condition for
reachability from a translated start. Given an actual old execution,
`Relocation.checkTrace` compares the resource table and each executed
instruction after renumbering functions, branch destinations and return
addresses. Local calls must still enter the corresponding body. Native
calls keep their complete function record and use the same effect
relation. An instruction at the pause can change if it has yet to run.

`Relocation.replay` constructs a path with the translated stack and the
same sequence of acquisitions, retains and releases for every token.
If the translated start passes the replacement's resume check, then
`replay_resume` proves the pause passes too, under context checking,
call admission and sound native effects. Each resource kind retains its
depth.

For a required slot, `Relocation.checkBinding` resolves the function
and its entry in each snapshot. Both indices must match the proposed
translation, even for a pause before the first step. Otherwise a change
to the entry alone could leave every visited instruction intact while
making the old path unreachable. Given a path from the old slot and a
successful publication check, `published_replay` uses the binding and
trace checks to derive a path from the new slot and the resume condition
for `published_resume`. The new path can be used again if another update
arrives while the call is still paused.

A publication can also check a finite region once for all pauses
from the same slot. `Relocation.checkRegion` requires the old entry,
every branch destination, each local callee entry and every call's
return address. Native calls need their continuation and matching
function record. They need no local body. A return follows the address
saved by its caller. `region_covers` keeps every saved address and the
current instruction inside the region, even through loops.

`published_region` derives reachability and the resume check for any
reachable pause without taking a log of executed instructions as input.
The region check is conservative. Changing a reachable but unvisited
branch can fail the check even if replay of the actual prefix succeeds.
It establishes no termination bound and still requires the old pause
to be reachable from the resolved slot.

For rollback, `Relocation.inverseAt` checks that the return map
recovers each instruction index, its owner and any call target in
the old region. It includes native targets because they may have no
body in the region. Indices outside these sets can change freely.
`reverse_region` proves that the translated region is closed in the
replacement and passes the replay checks in the opposite direction.

A task can keep running in the replacement and pause on a different
branch or inside a nested call. Given a path from the replacement
entry, `published_rollback` derives a path in the restored program
and validates the translated continuation for the same required
slot. The restored snapshot must still pass its policy, entry and
context checks. No prior trace from the old program is needed.

For a pause reached before publication, `Relocation.undo_pause`
restores the exact instruction, resource state and ordered stack of
callee indices and return addresses. The proof tracks newly pushed
callees as well as the continuations in the closed region.

`Relocation.rollback_after` also covers any finite continuation from
the translated pause. Mapping that continuation back yields a path
starting at the original pause with the same sequence of changes for
each resource token. Translating the restored endpoint again gives
the exact endpoint reached in the replacement.

The path witnesses possible execution without repeating native effects
on the running system. Register values, stack bytes and pointers still
need a separate transfer argument.

The [typed call cases](../../../runtime/tests/test_typed_calls.py)
exercise kernel admission independently.

Given a checked program and an initial verified scope including saved returns,
`execution_in_scope` preserves that scope and `no_trusted_target` excludes
calls to trusted members. Starting at an existing verified node with an
empty stack, `from_entry` guarantees that every finite execution ends at
an existing verified node. Each saved frame names the active callee and a
verified continuation in its caller. `calls_resolve` finds the admitted
function in the table. `returns_match` proves that a return with a nonempty
stack can resume the caller and preserve the remaining frames.

With an initially typed machine and sound native effects, `reached_call`
also proves the caller meets the callee's context and can sleep at each
blocking call. `NativeEffects.control_without_typing` illustrates why the
effect premise matters. A native call changes the interrupt flag, so the
return reaches the right node with the wrong state.

A scope can require a local verified body even for an otherwise
permitted kernel call. `LocalOnly.boundary` keeps the original tiers
of selected functions and withholds every resident grant. Use this
boundary for both the call scan and the required slots. Omitting the
root can leave no calls to check, but then its slot fails. Omitting
a callee fails at each call from a selected verified owner. An extra
verified body can introduce obligations even if it is unreachable.

`LocalOnly.discover` starts with the function indices bound to the
required slots. The finite graph walk follows each resolved call in
those bodies, including repeated targets and cycles. A missing or
out-of-range binding cannot become a root in the walk. The separate
root check in `LocalOnly.accepts` still rejects it.

For a context-checked program, `LocalOnly.least` proves that every
passing selection includes all discovered functions with verified
tiers. `LocalOnly.discover_iff` proves that the discovered set itself
passes whenever any selection can. For example, an unrelated body may
call an external function. Rebinding a required slot to that body
brings the call into scope. The minimum is over the resolved call
graph with fixed bindings and tiers, including every call site of
each selected verified body.

To compare tier tables for the same program, bindings, resource layout
and required slots, compute `LocalOnly.requirements` once. It checks
the discovered set under a hypothetical assignment that marks every
body verified. The check still enforces the root contracts, local
entry ownership and the ban on external calls. If it returns `none`,
`LocalOnly.impossible_iff` rules out every choice of tiers and bodies.

A returned list records obligations. Run `LocalOnly.gaps` with the
actual table to find trusted or unclassified bodies in that list.
For a context-checked program, `LocalOnly.gaps_iff` equates an empty
gap list with existence of a passing selection. Changing tiers outside
the list cannot affect this decision. Recompute the requirements if
the program, bindings or contracts change.

For many slot queries against one context-checked program and tier
table, `LocalOnly.available` starts at external functions, functions
without a verified tier and functions whose entry is missing or owned
by another body. It follows calls backwards to exclude their callers.
A cycle survives if all its bodies and everything they call qualify.

`LocalOnly.available_clean` proves that the remaining bodies have no
call violations. For each query, run `Publication.checkRoots` with
membership restricted to that selection. The query still checks the
resource layout, slot bindings and entry contracts.
`LocalOnly.available_iff_accepts` proves this gives the same answer as
searching all selections. By `LocalOnly.batch_iff`, if the resource
layout matches, a group passes exactly when each slot passes alone.
Even the empty group requires a matching layout.

The same decomposition explains why a group fails. First check the
resource layout. If it matches, `LocalOnly.impossible_batch_iff`
shows that a group has no possible tier assignment exactly when
some individual slot has none. Once the group passes this structural
check, `LocalOnly.gap_origin_iff` lets a reviewer trace each missing
body to one or more slots. For example, if two slots call the same
trusted leaf and all other required bodies are verified, that leaf
appears in both individual gap lists and is the only gap for the
group. The theorem compares membership and does not require the
walks to visit functions in the same order.

After an update, `LocalOnly.refresh` takes the current program and tiers
and an optional list of previously excluded indices. Start with an empty
list. The result contains the selection and an exclusion order for the
next update. Process the old order from the end. Keep an in-range index
once, only if its body is invalid now or calls a body already excluded
in this pass. Removing the last edge to a trusted callee can therefore
free a whole cycle. The remaining walk starts with the justified
exclusions and still visits newly affected callers.

`LocalOnly.refresh_eq` proves that the selection equals a full reverse
walk in function order for every input list, even after renumbering.
`LocalOnly.reuse_all` proves that the entire returned exclusion order
survives validation against unchanged inputs. This does not eliminate
the scan for new violations. Always recheck the root contracts.

For a checked program and a clean scan, `LocalOnly.reached` resolves
each reached call to a selected verified body with the correct entry
owner. This includes a call that has yet to take a step. Given a
verified location and matching frames, `LocalOnly.replay` transports
any finite execution to the same endpoint under any native effect
relation. In particular the relation can forbid all native steps.
`LocalOnly.resume` uses that case to preserve typing and the saved
call chain from a checked pause through the outer return. Use
`Publication.root_start` to obtain the initial pause at a required slot.

For a balanced program, `B2.local_return_history` applies the reverse
selection to an entire instruction trace from a required slot.
`B2.local_trace` replays the same addresses with native steps disabled,
so the token argument covers nested calls without a native effect
assumption. At an outer return, each ordinary token inherited at entry
has an empty history. Each other ordinary token has a sequence of
acquisition or retain and release pairs. Interrupt saves use a separate
stack and are outside this statement.

These results assume a complete list of resolved call targets, including
each indirect alternative. They do not establish termination, compare
the behavior of two different bodies or measure subsystem coverage.

[`SafeSleep.lean`](SafeSleep.lean) adds the B1 check on the same graph.
`B1.blocking_iff` proves that a target is marked exactly when a finite call
path leads to a blocking resident contract, an explicit sleep or a mutex
acquisition. The resource table distinguishes mutexes from spin locks.
The context check at the operation alone cannot rule out a wrapper that
enables interrupts before taking a mutex. Each productive pass removes
at least one edge, so the node count suffices even for cycles and shared
callees. `B1.declarations_irrelevant` shows that replacing the function
table leaves this check unchanged for fixed nodes, resources and boundary.

For a replacement under the same resident boundary, `B1.Incremental`
compares resolved caller-target pairs and owners of blocking operations.
A change from a spin lock to a mutex can add a blocking operation even
when the instructions are identical. Starting from additions and
deletions, `affected` follows callers in the replacement graph.
`unchanged` proves that every target outside this set keeps its mark.

`refresh` discards all marks in this set before propagating through
its nodes. Otherwise two recursive callers could keep each other marked
after losing their last path to a blocker. `valid_refresh` proves that
the resulting cache agrees with a full computation on every target.
The initial cache comes from `B1.initial`, and each result can feed
the next update. Direct reuse requires a valid cache for the previous
graph under the same resident boundary.

For an untrusted list, `certify` checks the previous graph in two
directions. First, each listed owner must have a blocking operation
or a call to a resident blocker or to an owner justified later in the
list. Two recursive callers cannot justify each other without a path
to a blocker. Second, no blocking operation or caller of a marked
target may be missing. The first check excludes invented marks and
the second catches omissions.

`certify_initial` and `certify_refresh` prove that both full and
incremental propagation produce certificates in the required order.
The same set of marks in a different order can fail this check.
`fromHint` then recomputes the replacement from scratch. For any
supplied list, `checkHint_eq` proves that the final decision agrees
with a full check, assuming complete resolved graphs and the same
resident boundary throughout the comparison.

`recheck_eq` gives the same admission decision as `B1.checkCalls`.
All call contexts are checked again. Moving an RCU release across a
call changes whether that call may sleep even if no mark changes.
The comparison still scans both graphs. No timing improvement is
assumed.

`B1.checkCalls` checks the context at each verified call to a marked target.
With the scope and typing premises above, `B1.reached_blocking_call` lifts
this check to the state reached before the call. In the shared-leaf example
the direct native call can sleep in both programs. Only the program that
releases its RCU read lock before calling the wrapper passes B1.

For an unmarked verified entry, `B1.nonblocking_entry` excludes blocking
instructions at the current PC and every saved continuation after any
finite execution. Each suspended callee is also unmarked. The proof
restricts the verified scope to unmarked members and shows that every
outgoing call from that scope keeps its original permission. It uses
context checking and call admission, without assuming `B1.checkCalls`
or native state postconditions. The converse does not hold. A function
can be marked because it contains an unreachable sleep instruction.

Starting with an empty stack at a verified entry, `B1.blocking_stack`
traces each suspended call back to its original input state. If the
current body is marked, every suspended callee is marked and its checked
entry context permits sleep. A return continuation alone would give the
state after the call. The result concerns declared entry contexts.
Relating them to runtime states also requires sound native effects.

With balanced frames, a typed start and sound native effects,
`B1.blocking_frames_clear` covers explicit sleep, mutex acquisition and
calls to marked targets. At each such instruction, the running state
permits sleep. Spin, IRQ-shared spin and RCU depths are zero there and
at every suspended caller's return point. This does not grant permission
to sleep at the return point. In the `irqReturn` example the callee
disables interrupts after sleeping and returns with interrupts off.

Complete target resolution (including callbacks), correct membership,
resource kinds and kernel facts are premises. These proofs do not cover
extraction, calls inside native code, later replacements or `livepatch`.

| Lean premise | Check that must discharge it | Current limit |
|---|---|---|
| `StaticConditions.writeAuthority` | [effects/source_effects.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/source_effects.cpp), [idioms/effect_field_writes.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/idioms/effect_field_writes.cpp), [effects/field_authority.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/field_authority.h), followed by `check_component_field_authority` before admission. | The certificate is indexed by version **and source function**, not merely by component name. Group membership cannot grant another function's writes. Completeness and extraction correctness are not mechanized. |
| `StaticConditions.sharedEffects`, `CompatibleState` | [effects/contract.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/contract.cpp), [effects/differential.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/differential.h) compare source-derived effects; shared-type/lock/protocol compatibility must be checked before co-running. | Effect inclusion alone does not prove `Independent`, which includes both memory and returned observations. There is no general implemented commutation checker or checked translation to Lean certificates. |
| `Provided`, resident entries and complete footprints | `entry_prepare`, BTF prototypes and program references; `ComponentPlan` import/closure and type-version checks. | Source manifest completeness, every indirect target and native exception remain obligations. `Body` is an abstract relation, not compiled eBPF semantics. |
| `Quiescent` | Task return boundaries and stack scans above, together with complete effect/entry footprints. | The core uses the conservative rule that a changed entry is not in any active operation's footprint. Global `entry_switch` permits retained old frames; those paths need an immutable-generation refinement before this core theorem applies. |
| `ObjectBound` | Creation-time operations-map retention and destruction release. | The logical lifetime theorem is checked. Covering all concrete creation sites, escaped references and native allocator facts remains an extraction/refinement obligation. |
| `Unreferenced` | Program/map ownership plus reliable-stack retirement and Linux's reference/RCU discipline. | Completeness of the concrete reference inventory is outside Lean. |
| `ResolutionMatches`, `DependentsGone` | Expected-generation checks, serialized entry/table publication, and a complete dependency registry. | General dependency registry and withdrawal checks remain open as described above. |
| Layout bijection and epoch quiescence | Field relocation and stopped-code epoch checks above. | A generated proof of field/default/value preservation for add/remove/rename/widen is open. The current theorem covers invertible address rearrangement. |
| Initial `WellFormed`, `RegistryWellFormed`, one binding table | Loader establishes resident targets and valid initial dependency resolution. | No initial Linux-state extraction/refinement theorem is provided. |

The static effect conditions are deliberately sufficient and conservative.
`Independent` requires observation-preserving commutation of individual
co-running commands; many correct lock-based implementations need a richer
protocol invariant to discharge it. Version trace soundness itself keeps the
original memory interleaving and needs no serializability assumption.

## Non-kernel instance

[Plugin.lean](../PluginHost/Model.lean) instantiates the bodies and static
certificates for a tenant-scoped plugin host. Tenant 10 runs version 1 and
tenant 20 version 2 of component 7. Requests overlap, emit their own version's
answer, and directly write the same shared address with identical effects.
`interleaved_execution` constructs the execution and `consistent` applies the
static soundness theorem. `swappedLayout` gives a concrete non-identity layout
with a proved inverse.

`Guarantees.lean` adds captured tenant-private pointers, direct reads, both versions in either tenant, own/peer representation and effect certificates, and `tenant_guarantees` for arbitrary admitted histories. The executable in [Examples/](../Examples/) runs the corresponding direct-memory plugin pattern. It is a native illustration; no C-to-Lean simulation is supplied.

The same model file also constructs a raw mid-operation switch: `mixed_live_action`
is possible, `mixed_has_no_fixed_action` proves that its provider cannot occur
under the operation's snapshot, and `unsafe_boundary_rejected` proves that
the switch fails the quiescence condition. These are checked symbolic proofs,
not claims about a deployed plugin host or a KVM execution.

## Buffer contracts and shared field grants

[`SafeFields.lean`](SafeFields.lean) checks each resolved call to a contracted
target separately. A concrete call site supplies a buffer and an inclusive
interval of possible byte counts. The lower bound must cover the body's
minimum. The upper bound must fit both the available capacity and the
declared scalar maximum. `B3.accepts_iff` proves that the endpoint checks
succeed exactly when the bounds are ordered and every count in the
interval meets the contract. A nonnull empty span can satisfy a zero-byte
demand.

A forwarding call instead uses the enclosing function's entry contract.
`B3.relay_step` requires a zero base offset and matching nonzero identities
for the buffer size and the count being passed. The callee cannot require
more bytes, lower the scalar maximum or ask for write access through a
read-only argument. These checks apply to unchanged forwarding without
additional branch refinements. A fresh concrete span needs its own proof.

`B3.relay_path` composes those checks along any finite chain, even when
different frames assign different scalar identities. `B3.reached_site`
resolves the initial call and proves the last callee's contract for every
count at that site. The empty chain covers a direct use. A particular
caller passing eight bytes cannot justify an eight-byte limit downstream
if the intermediate function accepts larger counts.

For a resolved operations-table slot, `B3.checkDispatch` compares the
branch arms with the nonempty target list supplied by the resident
resolver. `B3.dispatch_iff` proves coverage in both directions. Each arm
must be an indirect call with the same argument facts and continuation.
For example, if the caller may supply four to eight bytes, checking a
second arm only for four bytes could hide a maximum of four in that
method. The shared interval rules this out.

[`B3.Operations`](Operations.lean) follows one single-entry operations
map after successful creation. It describes the method fields of
[lookup and enumeration](https://github.com/eunomia-bpf/ebpfos-linux/blob/eafb0c23d0e9b1e3aafbe8b331458c26d1f99773/kernel/ebpfos/operations.c)
in a fixed snapshot. A row exposes program IDs, while dispatch uses
resolved targets. Missing overrides fall back to the native method.
A row containing only zeros is present. Deletion removes the row.
A failed edit leaves the preceding state unchanged.

`Attempt.commit_eq` relates a scan of the method fields to one edit.
The scan reads each native slot, including slots with a zero descriptor
and all slots on deletion. A nonzero descriptor must resolve in its own
slot. Success also requires temporary storage and a prepared code set.
`Attempt.failure` removes any failed attempt from a serialized history
without changing the final snapshot. In particular, a failed deletion
preserves the previous row. By `attempt_targets_iff`, a target staged before
another field failed cannot enter the caller contract through that
attempt. Allocation, native reads, resolution and code preparation
outcomes are inputs. The proof does not address resource reclamation.

`lookup_eq` and `next_eq` identify the only visible key. Enumeration
starts at zero for a present row, stops after zero and restarts on an
unknown key. `erase_history` shows that updates before deletion do
not affect later lookup. They can still matter to earlier callers.
`alternatives_iff` identifies the slot targets across all prefixes,
and `callers_iff` relates their joint contract to every individual
dispatch. This assumes serialized operations, a fixed native table
and accurate resolution. It does not establish concurrent snapshot
consistency, creation permissions or selection between maps.

A caller can start observing a populated slot after earlier replacements.
`dispatchTrace` records the binding at that point and after each edit.
A failed request repeats the current target. Deletion and an unbound
slot restore the original method. A retired target appears only if it
becomes visible again. `trace_at` relates each position to replay from
the starting snapshot.

For a fixed checked program and boundary, `trace_arms_iff` requires a
matching indirect arm for every observation and an observation for
every arm. `trace_rejected_iff` locates an incompatible ordered buffer
span at a specific edit count, even if the method later disappears.
At a reached branch, `reached_dispatch` excludes a trusted target and
proves the terminal buffer demand along a forwarding chain. The trace
records possible observations. It makes no claim about which one a
concurrent caller would see.

`B3.reached_method` applies at the branch before a target is chosen.
For every listed method, it finds an admitted call and proves the
buffer contract through any finite forwarding chain. When the branch
itself forwards an input, `B3.reached_relay` recovers the enclosing
function's entry contract from the checked arms. Even unanimous arms
cannot substitute a different scalar for the byte count, shift the base
or grant write access through a read-only entry. The final demand holds
on the forwarded view, with spare capacity and extra permissions hidden.

`B3.slotDemand` summarizes all alternatives. Take the largest minimum,
the smallest maximum and require a writable buffer if any method needs
one. An empty list or a method with no contract yields no summary.
Disjoint ranges give a minimum above the maximum, so no concrete length
can satisfy both. `slot_meets_iff` and `slot_accepts_iff` prove that the
summary is exact for a concrete count, a caller interval or a relay.
`checked_slot` derives this common contract from the checked call nodes.

For an ordered interval, `rejected_slot_iff` identifies a call arm
whose contract is missing or fails at an endpoint. If a method accepts
at most four bytes, a caller offering four to eight fails at eight even
if the other methods accept the entire range. The endpoint is a value
in the caller's stated interval. It need not occur in a particular run.

For a method table replacement, `replacement_iff` characterizes when
every caller of the old slot can keep its buffer contract. The new
list must be nonempty. Each target must accept the full old count
interval without demanding extra write permission. This covers both
concrete spans and relays with unchanged source contracts. A relay of
the old contract witnesses necessity even if all observed calls use
shorter buffers. When a buffer can supply the old maximum with exactly
the old permissions, `replacement_endpoints` reduces the comparison to
testing the two endpoints on that buffer.

`recheckSlot_eq` proves that the incremental check agrees with rebuilding
the common demand from the new list. It requires the actual old summary.
An unchanged declaration outside the old slot still needs a check when
added to the slot. For example, adding a writer invalidates a read-only
contract even if every previous method is unchanged. Each snapshot
still needs its own target resolution, call admission and body proofs.

These results assume the resident list is complete and the slot prototype
is correct. They exclude unresolved calls and target-specific refinements.

For a certified four-byte access, the body offset must fit the declared
minimum length. `B3.load_frame` proves readability and unchanged memory.
A store also requires a writable contract, a trusted owned resident type,
an operator grant and a request for the exact target, type, offset and
width. `B3.store_frame` preserves every byte outside the writable,
operator-authorized region regardless of the submitted requests.

`B3.Resident.bootPolicy` takes the value of `ebpfos_safe_writes` after
command-line processing. `bootPolicy_iff` requires the complete
`structure.member` key between comma or string boundaries. For example,
`item.counted` cannot authorize `item.count`. Leading spaces are significant.
`boot_allows_iff` proves that every permitted request has a single complete
entry that would suffice on its own, and that surrounding entries cannot
cancel that grant.

The [kernel lookup](https://github.com/eunomia-bpf/ebpfos-linux/blob/466d79b874f1375584e4267437533450ae5d7582/kernel/bpf/verifier.c#L9218)
uses [comma-delimited matching](https://github.com/eunomia-bpf/ebpfos-linux/blob/466d79b874f1375584e4267437533450ae5d7582/lib/cmdline.c#L203).
Correspondence assumes nonempty resident identifiers containing neither
dot nor comma, a faithful string up to the first NUL and successful
construction of the lookup key. An unset option is represented by the
empty string.

`B3.Resident.resolve` derives the grant for one word store from a
resident type index and the operator's list of structure and member
names. It takes the first named member at the exact bit offset that is
not a bitfield. Only then does it check the name pair, object extent
and integer layout. For example, a pointer at that position prevents
a later integer at the same offset from supplying the grant.

`resolve_iff` characterizes the selected member and all earlier members
in layout order. `allows_iff` also requires a writable demand and an exact
request by the storing subprogram. `named_store` proves that each changed
byte lies in that member and is writable, even when the operator also
grants adjacent fields. Decoding the resident layout and resolving leaf
types remain separate obligations.

For repeated stores, `Resident.Compatible` requires each writer's span
to be disjoint from the observed object or to agree on its base and
resident type. This is a pointer provenance premise. In the example,
moving the base back four bytes lets a request for the second word
overwrite the first even though the name and length checks succeed.

Under that premise, `denied_disjoint` uses word alignment to separate
each granted store from an aligned word with no grant. `protected_trace`
preserves the store events, even for writes of the same value, across
any finite sequence of certified writer instructions. Requests, owners
and argument spans may vary while the layout and policy stay fixed.
`protected_load` then executes a certified reader with its own borrow
and recovers the original word. Every memory change must come from such
a writer. Unrestricted environment writes are outside this guarantee.

To attribute stores to individual functions, `Resident.Issued` fixes the
request list and the writer body for each function across the trace.
It records the final callee after any forwarding calls. If two callees
store the same value at the same address, each needs its own request.
For every store overlapping the observed object, `issued_trace` recovers
that request, the resident grant and the exact body at the field offset.
Erasing the callee identities recovers the same memory execution and
the same sequence of stores. This assumes accurate call paths, argument
facts and body bindings for the snapshot.

For a fixed table of resident objects, the publisher can check the
alias premise once. `Resident.checkObjects` checks each nonempty extent
against the type layout and the address space. Comparing consecutive
objects in address order suffices to separate every pair.
`checkViews` binds each concrete typed writable argument at a call to
an object with the same base and type, sufficient capacity and write
permission. A shorter view is fine. Read-only and untyped arguments
cannot authorize a store, and forwarding preserves the original base.

Starting from `IssuedFor` with no alias restriction, `observe` recovers
an `Issued` execution for any object in the table. `objects_quiet`
therefore gives both an empty store history and an unchanged value
for every protected word across all listed objects.

`table_trace` reconstructs final memory by replaying the stores in order.
Each store fits inside a writable object and cannot overlap any other
listed object. Its offset identifies the resident grant, the final
callee's request and the certified body. For example, two objects may
have the same type and a grant for the same field. If only one object
is writable, `readonly_bytes` rules out even a temporary write to any
byte of the other. `outside_writable` also covers gaps between objects.
The table must describe real, live objects throughout the trace. These
checks do not establish the provenance of the supplied addresses.

For an aligned word inside the object, `Resident.writesAt` keeps the
values stored at its address in execution order. Alignment rules out
partial overlaps. If two writes to the word surround a write to its
neighbor, `word_history` retains both values for the first word even
when they are equal. `word_load` shows that a certified reader with a
live borrow returns the last of those values, or the initial word if
the list is empty. For a word without a grant, `protected_quiet` proves
the list is empty even when the final bytes alone could not distinguish
a write followed by restoration.

For an individual byte, `Resident.byte_history` identifies the last
covering store in the trace, its granted field and the byte of the
stored value that remains in memory. If no store covers that address,
the original byte remains. The address can be unaligned or in padding.
A store of the original value still appears in the history. The result
uses the same fixed layout, policy and alias assumptions as the word
guarantee above.

These results assume complete resolution of direct and indirect targets,
correct binding of contracts and certified bodies, and accurate argument
facts for every execution of each node. The verifier must establish the
base offset and scalar identities for each forwarding edge. Pointer
provenance, alignment and the lifetime of the backing span are premises.
Calls without a buffer contract receive no buffer guarantee.

## Original field stores

`FieldWriter.lean` covers the complete STXW/void-EXIT class with a 32-bit second
argument and a constant field of the original first pointer. `FieldStores.lean`
connects the actual exports to byte initialization, public/private separation
and retained reads. Every modeled own instruction has a proved exact memory
effect; the original writable lifetime and all-byte source authority remain
explicit contracts. No permission, bounds or version test is inserted.

| Checked rule | Implementing code | Scope of the result |
|---|---|---|
| `Generated.FieldSetKey32/FieldSetPrivate32.certificate`, `source_refinement`, `execution` | [field_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/field_certificate.h), `--lean-store` in [contract.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/contract.cpp), and [scalar.py](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/scalar.py) recognize a whole original store/void LLVM definition and validate its full ELF instruction fields in Lean. | Exactly one aligned nonvolatile/nonatomic i32 store of the second argument, original pointer plus nonnegative constant offset; no extra executable source effect. No general LLVM/frontend/ELF correctness theorem. |
| `FieldWriter.Borrow/access_authorized/instruction_effect/instruction_scope_frame` | Ordinary writable global argument and nonnull/BTF memory checks in [btf.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/btf.c) and [verifier.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/verifier.c); field source effects and [source_effects.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/source_effects.cpp) and [field_writes.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/idioms/effect_field_writes.cpp) supply the source write-footprint counterpart. | All four bytes require both a live writable object and original field authority. A writable containing object alone does not prove per-scope authority. Concrete caller ownership/lifetime extraction remains open. |
| `ByteEffects.resource_certificates/version_composition`, `FieldStores.private_store/public_read_private_write/public_private_writes` | The actual original bodies in [field_readers.c](../Examples/field_readers.c) write either the retained or private field. [field_readers.bpf.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/field_readers.bpf.c) supplies test anchors, while [field_readers_check.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/field_readers_check.c) compares native and verified/JIT bytes and interleaves actual private BPF stores with retained reads. | Original field separation discharges the modeled read/write and write/write conditions. The fixtures add no guard to the original leaves and are not inserted into Linux call paths. General semantic invariant/commutation inference is still open. |
| `FieldStores.construct_record` | Both same-source leaf stores, compiled by the existing LLVM BPF backend and executed by the upstream [x86 JIT](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/arch/x86/net/bpf_jit_comp.c), initialize the eight-byte record. | Complete executions and decode results for every 32-bit key/private value and valid original base. This does not prove an arbitrary enclosing encoder, queue publication protocol, native ABI or JIT. |

The kernel run's concurrent writer executes the actual private-store BPF
function, without rewriting the retained field through a host map update.
The native in-process example directly calls the same C store while its other
thread reads the retained field. Their finite executions are separate from
the universal byte/ISA proofs and from the distributed resource interpretation.

## Byte executions in the running system

`WordBridge.lean` connects original load/store instructions to
`Core/WordRunning.lean`, whose one byte heap implements the original scoped
calculus. The logical address denotes a nonoverlapping four-byte cell;
`WordMemory.aligned_address` supplies the original physical-address relation
from alignment. This map is ghost proof data and inserts no runtime division
or accessor. Writes require source 32-bit values, not a call-path range test.

| Rule | Implementing code | Remaining interface |
|---|---|---|
| `WordMemory.view_write/direct_memory`, `WordBridge.read_primitive/store_primitive/public_reader/private_writer` | [field_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/field_certificate.h) checks the original layout/offset and complete ELF body. Original [field_readers.c](../Examples/field_readers.c) loads/stores are ordinary LLVM/BPF instructions. | Nonoverlapping four-byte words, original pointer-to-cell resolution and live object extent. Arbitrary packed/overlapping fields, native frontend/ELF/JIT correctness remain open. |
| `WordBridge.read_action/store_action`, `WordRunning.project_step/certified_history/mixed_guarantees` | Same original leaf bodies, ordinary writable/readable BTF global arguments in [btf.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/btf.c) and [verifier.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/verifier.c), and the existing scope publication/boundary mechanisms mapped above. | The selected instruction effect and byte-system action are derived. Native argument ownership, complete operation footprints, real boundary/stack correspondence and whole-kernel execution remain contracts. The store event records data written, not a void C return. |
| `WordMemory.cell_visible/physical_noninterference`, `WordRunning.local_pair_guarantees/infinite_mixed_guarantees` | Original source field authority and the normal verifier's object/field bounds, with original scope-bound entry selection and immutable object bindings described above. | All four bytes have one declared cell scope. Semantic local invariants and native/trusted peers require their stated proofs/contracts; verifier type compatibility alone does not supply them. |
| `WordRunning.byte_rollback_available/byte_rollback_exactness/byte_rollback_runnable` | Saved entry generations, cold inverse journals and original quiescent publication/retirement code mapped above. | Current bytes are retained exactly; saved touched targets must remain resident/runnable and required untouched bindings stay current. Full native lifetime/operation correspondence is not inferred from the model proof. |

The actual field read/store KVM fixture supplies restricted instruction/JIT
execution evidence. The new word/system proofs extend that semantic connection;
they do not assert a full native kernel execution bridge or general migration.

## Byte layout epochs and current-data return

`ByteEpoch.read_after_transfer/write_after_transfer` join actual original
field instruction execution with the retained-word semantics after transfer.
Original pointer bounds and its statically compiled target-field resolution
remain explicit. `deployed_layouts` uses actual source/ELF definitions for
old offset zero and new offset four; the new writer stores exactly that field.

| Rule | Implementing code | Limit |
|---|---|---|
| `EvolvingBytes.physical_step/composition/infinite_composition` | Original field loads/stores in [epoch_words.c](../Examples/epoch_words.c), compiled through the same [field_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/field_certificate.h); existing object, scope, registry and trust code is mapped above. | The complete byte post-state and original observations are derived. Native metadata/stack/ownership extraction remains an interface. |
| `EvolvingBytes.migration_preserves_state/private_default/migration_future` | Retained/default fields in the shared [core_fields.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/core_fields.cpp) and [side_fields.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/side_fields.cpp), with stopped population handling in [epoch_snapshot.h](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/epoch_snapshot.h), supply the concrete migration counterparts. | Model transfer is a total byte-heap transformer on 32-bit cells. Native allocation, traversal, pointers and a compiler-wide proof of generated migration are not provided. |
| `ByteEpoch.read_after_transfer/write_after_transfer/deployed_layouts` | Three original bodies in `epoch_words.c`, normal verifier BTF-size/nonnull contracts, and the upstream x86 JIT; [epoch_words.bpf.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/epoch_words.bpf.c) supplies test anchors only. | Same original leaf bodies run natively and as ordinary verified/JIT programs. Their argument-to-relocated-field relation is a required original caller fact. |
| `EvolvingBytes.complete_return/representation_return` | Retained entry generations, inverse journals and stopped epoch mechanisms above; [epoch_words_check.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/epoch_words_check.c) illustrates current-data layout return using actual old/new JIT readers and the new writer. | Cold native C copies are illustrations, not an extracted native migration proof. Model transition counts do not bound native population work or wall time. |

The test driver drains its synchronous calls before transfer, initializes the
added word, performs an actual new-layout BPF write, changes current retained
private data, and returns using the current live map contents. It tests old/new
co-resident programs; it does not assert a general native kernel entry/type
publication proof. Every fixture leaf records its ordinary memory contract
and needs no additional verifier-scope option or call-path guard.

## Finite stopped copy plans

`FiniteTransfer.lean` supplies `FiniteCopy.plan_store`: a certified original
STXW/EXIT body implements exactly one finite-copy cursor step and preserves
its full source field authority. `argument_data` proves that a 32-bit plan
value survives the original 64-bit argument convention. `deployed_code`
uses the actual old/new readers and new writer exported from `epoch_words.c`.
The original pointer-to-field resolution and live allocation remain required.

| Rule | Implementing code | Remaining interface |
|---|---|---|
| `FiniteTransfer.written/unwritten/byte_frame/append/commute` | Retained/default field copies are emitted by [core_fields.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/core_fields.cpp) and [side_fields.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/side_fields.cpp). [epoch_snapshot.h](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/epoch_snapshot.h) holds stopped snapshots and publishes converted records. | The proof executes explicit nonoverlapping four-byte plans on immutable source snapshots. Extracting every generated plan, arbitrary nested/pointer fields, allocator ownership and native copy correctness remain open. |
| `FiniteTransfer.terminates/remaining/completion_invariant`, `population_word/return_word`, `population_length/return_length` | Finite live counts, frame size/capacity, record snapshots and publication loops are in `rt_epoch_snapshot_begin/add/finish/commit` in `epoch_snapshot.h`; generated population conversion is in `core_fields.cpp`. | The checked count is modeled word stores per supplied plan, not native instructions, elapsed time or discovery of every owned live object. |
| `FiniteTransfer.epoch/prepared_eq/preserves_state/future/available_epoch/available_future` | Cold migration preparation and original quiescent publication are implemented by `epoch_snapshot.h`, [component_version.py](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.py) and the entry-generation mechanisms above. | Static plan values and correct untouched target storage must be established. The finite pointer-free algorithm theorem does not establish a general native migration compiler or boundary/stack bridge. |
| `FiniteTransfer.round_trip/return_ignores_added` | Forward/return generated migrations and current-data captured epochs use the same generators and snapshot code. [finite_records.c](../Examples/finite_records.c) illustrates finite current-data conversion. | An accepted return reads current retained data. `rt_epoch_snapshot_restore` instead undoes a failed preparation using its saved backup; it is not claimed to implement current-data return after accepted writes. |
| `FiniteCopy.argument_data/plan_store/deployed_code` | Actual exported source/ELF certificates through [field_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/field_certificate.h), original `epoch_words.c` store bodies, ordinary BTF contracts and upstream verifier/JIT. | Per-field complete instruction executions are proved. Native/JIT correctness and original caller ownership remain explicit; no arbitrary loop/compiler proof follows. |

`finite-records` is a native cold-loop illustration. Its separate buffers,
current-data changes, added-field independence and surrounding guards are
checked in KVM. C loop extraction and native allocation are not proved by
that finite run; original ordinary reader/writer bodies are unchanged.

## One-buffer stopped transfers

`EBPFOS.InPlaceCopy.plan_store` derives a
current-heap copy step, a complete certified original field-store execution
and the same full field authority. It uses the existing exported body with
the source and target interpreted as the same current heap. Whole-plan read
ordering and live caller arguments remain static/original obligations.

| Rule | Implementing code | Remaining interface |
|---|---|---|
| `InPlace.input_frame/refines/snapshot`, `grow_safe/compact_safe`, word/frame/bounds/length results | [inplace_records.c](../Examples/inplace_records.c) implements the checked high-to-low growth and low-to-high compaction algorithm as a native illustration. Product [core_fields.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/core_fields.cpp) and [epoch_snapshot.h](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/epoch_snapshot.h) instead use stopped captured source records and publish converted data. | The one-buffer algorithm and static read/write ordering are proved, not extracted from arbitrary generated migration C. No automatic general in-place compiler is claimed. Machine addresses, live buffer extents, object/interior pointers and C/weak-memory semantics stay explicit. |
| `InPlace.terminates/remaining/return_safe/return_length` | Finite loops in `inplace_records.c`; population bounds and original quiescent snapshot publication in `rt_epoch_snapshot_begin/add/finish/commit`. | Model word stores count actual moves. No native instruction, discovery, scheduler or elapsed-time bound follows. |
| `InPlace.prepared_eq/epoch/future/available_epoch/available_future` | Original stopped epoch, registry/entry generations and snapshot publication code mapped above. | Whole-state refinement needs static plan values and correct uncovered current storage, plus global operation quiescence and matching compiled formats. The concrete host discharges one finite supported-arena case. |
| `InPlace.return_retained/retired_zero/return_untouched/return_frame/round_trip/return_ignores_added` | `inplace_return_clear` copies current fields and explicitly clears retired capacity. Product `rt_epoch_snapshot_write` in `epoch_snapshot.h` copies the converted live bytes and zeros `storage_bytes - target_bytes` in the managed tail. | Compaction alone retains the current tail. Exact all-byte round-trip needs the original spare tail to be zero; output independence needs retained data and the ambient frame to agree. Pointer/protocol preservation and arbitrary native migration extraction remain interfaces. |
| `InPlaceCopy.plan_store` | Actual original field instructions and [field_certificate.h](https://github.com/eunomia-bpf/ebpfos/blob/main/verifier/tools/componentizer/effects/field_certificate.h), original BTF contracts and normal verifier/JIT. | This proves the exact per-field instruction effect and authority. Original caller ownership, compiled loop/source and JIT correspondence are not inferred from the native example. |

The new KVM native example operates on one uint32 array with reserved capacity;
it compares current fields, tail clearing, complete unchanged byte return,
added-field independence and guard bytes. It adds no ordinary-path checks or
wrappers, and is not a general pointer-migration or native compiler proof.

## Native graph allocation and x86 publication

The follow-up separates the native memory algorithm, x86 data ordering and
instruction synchronization. Compiler/JIT correctness is outside its scope.

| Checked rule | Implementing code | Scope and original contract |
|---|---|---|
| `NativeArena.allocated/allocation_valid/allocation_extent/allocations_disjoint/failure_exact/initialized` | [native_graph.c](../Examples/native_graph.c), `native_reserve`, is the executable native arena instance. | The initial native backing range is reserved, owned and live. Cursor/capacity arithmetic, fresh initialization, nonoverlap and old-memory frames are proved; Linux slab/glibc implementation and arbitrary allocator extraction are not claimed. |
| `NativePointer.encode_injective/aliases/rewrite_pointer`, `PointerTransfer.converted/graph_transfer/roots_transfer/native_transfer` | `native_point/native_forward/native_copy/native_prepare/native_roots` in `native_graph.c`. Product [core_fields.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/migrate/core_fields.cpp) and [epoch_snapshot.h](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/epoch_snapshot.h) implement retained/default field conversion and stopped publication, not this arbitrary relocating graph algorithm. | Every owned pointer field and external root is declared; arbitrary finite cycles, aliases, NULL, retained interior bytes and one-past values are covered. Unowned pointers remain opaque scalars. Numeric address observations and pointer arithmetic crossing reordered fields need their own compatibility argument. |
| `PointerTransfer.dereference/direct_store/follow/retained_return` | Direct C dereferences in [native_graph_example.c](../Examples/native_graph_example.c); inverse `native_copy` reuses the retained allocation. | Ordinary reads/stores follow native pointers without forwarding. Return uses current data, not the preparation backup. Old allocation lifetime and stopped complete roots are original ownership/boundary facts. |
| `X86Stop.machine_step/history/all_drained` | `ack_state/multi_cpu_stop` in [stop_machine.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/stop_machine.c) use locked `atomic_dec_and_test` after IRQ disable; the controller waits for all online CPUs. | Existing locked acknowledgments drain FIFO stores. CPUs outside the participating set must have no relevant pending writes. No ordinary call-path check is added. |
| `TSOPublication.machine_step/machine_history/initial_drained/completion`, `X86Switch.stopped_publication/publication_exact` | `text_poke_quiescent_update` in [text-poke-epoch.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/arch/x86/kernel/text-poke-epoch.c): leader updates data/text before `smp_store_release(finished,1)`; followers use `smp_load_acquire`. | Normal coherent x86-TSO memory, aligned atomic modeled locations and a fresh private completion flag. Actual patch-byte encodings refine the abstract target under the existing stopped text-poke contract; no instruction encoding, compiler or JIT proof is claimed. The leader drains before treating its own marker as global. |
| `X86Switch.synchronized/switch_linearizability` | All CPUs execute `sync_core()` in the same callback; [sync_core.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/arch/x86/include/asm/sync_core.h) selects SERIALIZE or IRET. `entry_commit` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) uses `smp_text_poke_quiescent_transaction` under the entry mutex. | Architectural serialization refreshes the modeled instruction view after publication. TSO alone does not specify instruction fetch. All operation boundaries and CPU participants must be covered; entries remain resident through retirement. Histories preserve actual invocation/response and direct-call observations. |

The independent `x86_publication.c` illustration uses stopped POSIX threads,
release/acquire completion, CPUID serialization and direct native function
pointers. It tests the native shared-memory protocol; it neither patches
kernel instructions nor proves C compilation. The universal ordering result
is the Lean theorem, rather than an inference from a finite stress run.

## Rule-based outermost selection

`Core/RuleSelection.lean` is the general selection model. A `Provider` is
unbound code; `Scope` is an observation/ownership label, including arbitrary
`policy` domains. A pure rule returns a complete entry configuration from an
operation context. A cache is a lazily resolved result for one stable context
and rule epoch. Current-cache readiness is an outer-boundary condition; no
rule or epoch lookup is performed by `action`.

| Checked rule | Implementing code | Exact contract |
|---|---|---|
| `RuleSelection.outer_selection/preservation` | `ebpfos_rule_resolve`, `rule_update`, `rule_detach`, `ebpfos_rule_cache_resolve/quiescent` in [kernel_rule.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/kernel_rule.c), with [bpf_kernel_rule.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/include/uapi/linux/bpf_kernel_rule.h) and [kernel_rule.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/kernel_rule.c). | Rules are verified, helper/map-free programs over scalar context. Loaded version sets compose into a complete table choice. Cache context/sampling inputs stay stable; update/removal advance a fresh epoch, with no counter wrap while a cache can survive. Actual rule/source evaluation correspondence remains explicit. |
| `RuleSelection.guarantee_one/infinite_consistency/inner_choice/origin_history` | `ebpfos_rule_cache_resolve(cache, inherited, ...)` retains an inherited decision instead of evaluating another rule. `ebpfos_rule_operations` chooses the table from retained rule generations. | Outermost callers supply current decisions; every inner binding and queued continuation inherits that exact decision. The generic mechanism exists; production syscall/object/shared-slot and arbitrary callback integration remain L6 work. Mathematical root history is not a runtime lookup. |
| `RuleSelection.queued_resident/queued_blocks_retirement` | `ebpfos_rule_decision_get/put` retain rule generations and their operations sets. The actual NAPI callback in [kernel_rule_fixture.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/tests/kernel_rule_fixture.c) holds a retained decision after rule update/removal. | Existing queue ownership must keep the decision until every callback and descendant finishes. Releasing an outer cache does not release queued work's separate references. No new counter/check is added to an ordinary method by the theory. |
| `RuleSelection.selected_memory_projection/mixed_composition`, `EBPFOS.Rules.histories/selected_leaf` | Same original certified source/ISA leaves and static field/effect contracts described above; normal table dispatch uses the installed choice directly. | Rule selection alone does not establish representation, scope permission, source or JIT correctness. The selected provider needs the same static/mixed-trust certificates and resident-code contracts. |

The older object-lifetime instance keeps creation-selected tables as one
draining policy. It does not require every object to keep one choice forever.
The rule/cache model permits a compatible new choice after quiescence;
layout changes additionally require the checked transfer and ownership facts.
A scope label is never an attachment of a provider to a cgroup or object.
`Instances/EBPFOS/RuleSelection.lean` supplies the new restricted-body instance;
its source/ISA proof does not claim complete L6 production integration.

### Scoped rule ownership

[`Rules.Ownership`](RuleSelection.lean) checks the inputs to selection.
Each link reserves native task addresses and original operations tables
across all its prepared versions. Two versions of one link can name the
same table. Two independent links can reserve it only for disjoint
subtrees. A currently inactive version still matters because a new
selection program can choose it later.

`conflict_iff` relates the pairwise check to a common ancestry path and
target. The path consists of group identities from the root through the
current group. An empty scope covers every path. For nested groups the
deeper path witnesses overlap even if no task currently occupies it.
`attach_iff` proves the check necessary and sufficient to preserve at
most one owner per path and target in an exclusive list.

`exclusive` preserves this property through serialized attachment,
program replacement, detach and group removal. `stale_after_replace`
requires the first replacement to change program identity. Reinstalling
the same program leaves that identity current. `rebind_iff` shows that
removing a group frees a candidate exactly when every conflicting link
belonged to the removed group. A surviving ancestor can still block it.
`selected_once` counts contributions in a single snapshot for arbitrary
program results, including zero and out-of-range selections.

`competing_attachments` considers two links that each pass the ownership
check against the same initial list. In either order, once the first
link publishes, the second passes exactly when the two do not conflict.

`Handle` keeps an open link's program visible after removal. Its
`active` list omits a detached link. With a matching expected program,
`competing_updates` shows that the first update that changes the program
leaves the other attempt stale. Reinstalling the same program advances
the epoch but leaves the comparison valid.

Explicit rollback removes one link and leaves the group live.
`unlink_orders` covers unconditional and conditional updates. If rollback
wins, an update reports detachment even with a stale expected program.
A successful update before rollback leaves the replacement program on
the open handle. Repeated unlink has no additional effect.

`rebind_after_unlink` characterizes the next ownership check. The new
link can use targets released by rollback and targets that were free.
A different link in the same group keeps all its reservations.
For any target previously reserved at the task's path,
`selection_after_unlink` rules out any contribution from surviving
links. After rebinding, only the new link can select that target.
This describes new selections. Existing work retains its own provider.

`offline_effect` counts one epoch increment per link removed from the
group. In `removal_orders`, an update before removal adds one more
increment and the open handle retains the new program. Removal first
leaves the old program and the update reports detachment. Both orders
leave the same published links. The counts assume serialized operations,
successful allocation, no unrelated publications and no epoch wrap.
The [group lifecycle cases](../../../runtime/tests/component_cgroup_guest.py)
exercise these orders separately in a guest.

`Handle.History` follows one open descriptor through any finite sequence
of these operations, without new attachments or unrelated publications.
`History.accounting` computes the epoch increase as the number of
installed programs plus the decrease in the active link count. Failed
updates and repeated cleanup add nothing. After detachment the retained
program stays fixed, even when taking the group offline removes peers.

`History.same_epoch` shows that if the epoch stays fixed, the entire
handle stays fixed. Comparing just the program cannot establish this.
For example, installing a different program and restoring the original
advances the epoch twice. A later update expecting the original program
can still succeed. The comparison tests program identity alone.
`History.preserves` carries ownership and the prepared entry checks
through every such sequence.

`History.disjoint` fixes a task in a disjoint subtree and holds its
context and selector evaluation fixed. The ordered list of links
contributing to its target stays identical, even when taking the other
group offline removes several links. `History.outside_scope` needs only
that the task lies outside the affected subtree.

When a pinned link is [opened again](../../../runtime/link/component_version.py),
the [rule query](../../../runtime/link/component_version.c) checks the link
type before interpreting the shared fields. `Reopen.rule_iff` requires
the rule tag on both the initial probe and the later read. The second
read supplies the reported fields. `Reopen.history_report` relates them
to the epoch and attachment state after a serialized history, assuming
coherent snapshots. A failed initial probe falls back to the entry path
without validating the descriptor. For an entry, `Reopen.entry_members`
preserves all member pairs in order given a complete, consistent read.

`checkAlternatives` checks the required entry slots for every target
in every version of one link. Two versions can name the same table but
resolve its slots to different functions. Even a version with no call
edges must provide a verified local entry for each required slot.
An empty list of requirements for a listed target fails the check.

`alternatives_iff` shows that scanning the prepared alternatives covers
exactly the checks needed for arbitrary selection programs and ancestry
paths. For the reverse direction, a constant selector can choose any
version in its own scope. `replace_preserves` keeps that result when
only the selector changes. With a clean prior call snapshot and a
successful [publication recheck](SafeCalls.lean), `selected_root`
gives one contributing link, a nonempty set of required slots and a
verified start for each slot. Every finite execution from that start
excludes trusted call targets while the snapshot stays fixed.

This result assumes the versions of the link are represented in one
context-checked program with a common resource layout. Resident policy
must supply all required slots and the actual resolution for each
version. A zero or out-of-range selection provides no entry guarantee.

`retained_root` follows that selection through a live operation.
At the outer boundary, decoding the provider for each required slot
must yield the function resolved for the chosen version. For any
queued or active descendant of that operation, the provider remains
resident and cannot retire. Its entry retains the original verified
call boundary even if a later rule selects a different version for
new operations. This uses the original program and resident contracts.
It assumes that decoding a retained provider and slot continues to
identify that body. It does not transfer the proof to a new body or
cover work after its last reference is released.

The [ownership check and updates](https://github.com/eunomia-bpf/ebpfos-linux/blob/574c81e469d66091ab24f5e82a54ad8b76166543/kernel/ebpfos/kernel_rule.c#L471)
supply the implementation reference. The proof assumes accurate target
and ancestry resolution, stable group identities and serialized publication.
Liveness checks, resource limits, locking, program verification and
correspondence to a complete cached choice remain separate obligations.

## Queue drain before representation movement

| Checked rule | Implementing code | Original boundary contract |
|---|---|---|
| `RuleTransfer.queued_blocks_transfer/publish_preserves/preservation` | Existing operation boundaries and retained `ebpfos_rule_decision_get/put` in `kernel_rule.c`; stopped migration publication in `epoch_snapshot.h` and `component_version.py` as mapped above. | Representation movement requires all affected active and queued work to drain. An idle outer cache does not establish this. Complete syscall/object/work/timer/bio coverage remains L6/L5 integration work; the generic decision API is not claimed to discover every queue. |
| `RuleTransfer.allocated_graph/retained_graph/consistency` | Portable native reserve/copy/root executor in `native_graph.c`, exercised jointly in `late_graph.c`; product retained/default population conversion remains the separately named snapshot implementation. | Initial arena and retained allocation ownership, complete pointer roots, typed source graphs, original method/layout compatibility and fully stopped epochs are required. The model derives actual copy effects; it does not assert the product already implements arbitrary graph relocation. |
| `RuleTransfer.caches_stale/failure_available` | Rule update/removal advances the epoch; `ebpfos_rule_cache_quiescent` restores the resolver at the original boundary. Allocation failure precedes migration publication. | Old decisions held by queued work remain valid until release, but movement waits for them. A failed native reservation preserves the running state. Epoch freshness and cache-context stability retain the contracts above. |

The joined result keeps fixed-root traces through the concrete graph epochs.
It does not promote cold boundary premises into a native kernel execution
proof or infer compiler/JIT correctness. The plugin counterexample names the
otherwise dangerous gap between cache quiescence and whole-operation drain.

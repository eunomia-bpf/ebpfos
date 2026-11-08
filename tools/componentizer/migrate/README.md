# BTF migration compiler

`layout_users.cpp` is the Clang frontend reader `ebpfos-layout-users`. Its plugin
arguments are an output path and optional record names. With no record filter it
reads every nominal record, including anonymous and local records. It computes type containment
over the source AST and records users before optimization, including interfaces,
casts, sizeof/offsetof and inline bodies. Unaccounted assembly and non-function
layout values remain explicit. `runtime.link.layout_users.publication` joins
configured-source facts to final native units and component entries; the public
`components plan-epoch` command writes the resulting publication. `ComponentEpoch`
then publishes distinct component BPF objects through one entry journal. This
closes supplied configured-source users; live populations and complete
image-source intake remain separate obligations.

`layout_flow.h` adds nominal record identities, static/automatic object storage
sites, parameter aliases, return summaries and individual call arguments to the
same configured-source document. `runtime.link.layout_flow` composes return and
parameter flow across source units, including erased `void *` interfaces. It
substitutes each call separately: a shared allocator or release function becomes
a user of each associated type without joining its callers. Pointer fields,
including arrays, global pointer slots and aggregate initializers carry type
associations between source units. Typed reads constrain opaque allocation
results; stores and return aliases connect their release users. Allocation size
and ownership transfer attributes retain the compiler's parameter indexes and
ownership domains, without a type-specific allocator list. Symbolic indirect-call
summaries substitute callback and payload arguments together at each direct call,
including recursive wrappers, function-pointer fields, arrays and initializers.
Resolved callback casts and return aliases feed population and lifetime users.
Header-local function identities include the configured source unit, so distinct
macro-selected bodies do not inherit each other’s users. Unknown indirect calls
and missing external bodies retain explicit obligations, including when a known
effect attribute alone cannot prove complete layout users. These facts automatically
join `publication`'s source users; `owned_publication` without a type list selects
all catalog-owned records. `components discover-users` also defaults to all
records. Storage declarations describe source populations, not a live heap
snapshot. Complete primitive effects, indirect targets, arbitrary pointer indirections,
live enumeration and quiescence are still required before general migration can be
admitted. This analysis neither selects an execution tier nor refuses function
compilation. `epoch.sources` in `prepare_layout_update` supplies the image catalog,
source-unit inventory and configured source documents. After the compiler finds
layout changes, `epoch_publication` derives their ownership and complete source
user publication from those inputs; a cached `epoch.plan` cannot replace that
closure. The existing live population adapters remain separate inputs.

`static_roots.cpp` binds every unconditional static record view to its original
LLVM allocation and emits symbolic span descriptors beside that allocation.
It cross-checks the AST's offsets, dimensions and nominal record against the
allocation's source type. Function statics and separate header-local instances
keep their source function and translation unit identities. Unknown extents,
conditional union alternatives, read-only, thread-local and missing allocations
remain explicit storage obligations. `runtime.link.static_populations.prepare`
joins all supplied source documents with these descriptors and retains dynamic
allocation and lifetime obligations. `runtime/link/static_population.h` enumerates
the spans only inside the stopped epoch, using the existing grouped capture and
rollback protocol. It adds nothing to an ordinary method. This supplies static
enumeration data; it does not establish ownership or completeness of a live heap.

`ComponentVersion.build_migration(component, callback_ir, conversion_ir,
symbol=..., work=..., out=...)` links a BTF-generated conversion into an
ordinary BPF epoch callback and packages its entry. `migrate build-link-migration
OUTPUT` builds the LLVM linker. It requires matching little-endian 64-bit
pointer ABIs and the conversion's exact callable declaration, inlines the
conversion, and runs LLVM optimization before the upstream BPF backend. The
result has no native conversion import. The callback still supplies population
enumeration, stable temporary storage and snapshot/publication operations;
compilation alone does not establish their ownership or state-preservation
contract. The scalar epoch fixture uses native snapshot/commit/restore helpers
and a verified BPF conversion, with full population comparisons and a zero
native-conversion counter. This does not complete arbitrary owned-type users
or dynamic object lifetimes.

The same BTF conversion can run at object first access through
`runtime/link/object_epoch.h`. A Native owner tags each allocation with its
prepared layout/conversion generation and supplies a one-object adapter. The
ordinary L1 entry link admits Native or verified conversion programs; a workspace
of one record does not copy the complete live population. The owner must drain
old operations/aliases before conversion and isolate undo state before any
failure. This path changes no selection rule or ordinary method, and supplies
no general Linux lifetime proof. See `runtime/link/component_version.md`.

`ComponentVersion.build_population_migration(conversion_ir, layout, entry=...,
max_objects=..., helpers=..., reverse=..., work=..., out=...)` compiles the shared
`runtime/link/epoch_population.bpf.c` template and links the BTF conversion.
The generator report supplies the old/new record sizes. Each APPLY obtains a
fresh live count, checks it against the source population's capacity, converts
only those records, and commits once. Empty populations still publish their
new layout. The adapter protocol is in `runtime/link/epoch_population.h`:
prepare snapshots current live objects; commit publishes their converted
values; restore undoes a failed stopped transaction. Saved addresses are not
object references and must not be reused across epochs. Native adapters for a
bounded private list exercise allocation, free and address reuse between epochs.
`runtime/link/epoch_snapshot.h` supplies the native backup/commit/restore
implementation for fixed-extent records; adapters provide its storage and
current live payload addresses while CPUs are stopped. For added fields,
the Native owner retains one generation state cell per object. The BTF
version generator emits GM_GENERATION_COUNT, GM_GENERATION_BYTES,
GM_GENERATION_RANGES and GM_GENERATION_DEFAULTS from its existing default plan.
Cells pack these field bytes in that order. The owner initializes a cell on
object birth and keeps it through reverse/reapplication; freeing and reusing a
payload resets the cell for the new object. Snapshot descriptors bind cells
alongside freshly enumerated payloads through add_state or enumerate_add_state,
so enumeration order and payload address reuse do not select old state.
commit_version saves current added values before reverse stores and restores
them after forward stores. Ordinary and grouped capture back up those cells;
restore undoes both payload and state changes after a cancelled transaction.
The caller supplies disjoint live cells and backup storage, along with complete
owned-type users. No allocator discovery or ordinary-method lookup is added.
Job 68 on repository d9e9cdf192, Native kernel 8d31d6752, passed this
existing LLVM conversion and snapshot path on host and in KVM: 128 population
transactions over three owner-bound cells, changing enumeration order, object
recreation at the same address and 16 cancelled transactions. It also retained
the 256 generated-value copies. This executes a bounded Native owner, not
verified BPF migration or automatic Linux allocator discovery.
General Linux owner/lifetime discovery and verified live-population adoption
remain separate obligations.


`ComponentVersion.build_population_epoch(populations, entry=..., reverse=...,
work=..., out=...)` composes multiple supplied populations into one callback.
Each item supplies `conversion_ir`, the BTF `layout` report, `max_objects` and
its three `helpers`. Use the matching reverse conversions when `reverse=True`.
The LLVM linker joins private workspaces and makes their population functions
internal component members; there is one loadable entry program. APPLY first
snapshots and converts every population, then commits all of them. UNDO visits
only populations reached by that transaction, in reverse order, including a
partially prepared or committed population. This avoids restoring an unvisited
population's stale snapshot after a later epoch fails early. All populations
must be disjoint, all helpers must honor the stopped-transaction protocol,
and their users must be published together by the entry link. Native source
adapters using `epoch_snapshot.h` reject overlapping spans within one
population. For each later population, `rt_epoch_snapshot_add_disjoint` checks
every earlier finished snapshot before copying a proposed object. Spans use
allocator `storage_bytes`, including spare capacity, rather than only current
field bytes. Duplicate, partial-overlap, NULL and wrapping spans refuse during
stopped preparation; valid adjacent objects and later address reuse remain
allowed. The caller must supply every earlier population in this transaction;
the helper proves no general alias discovery, ownership or lifetime fact.
Temporary storage must also remain separate from live objects.
The builder does not infer these ownership, allocation or complete-user obligations.
An optional `helpers.collect` names a source adapter that only enumerates
addresses and records its source frame. Every population must provide it or
none may provide it. The LLVM group linker emits all collection calls before
any prepare/conversion call; its rollback still visits only reached members.
`runtime/link/epoch_capture.h` validates all declared source/backup data buffers
against supplied payloads and private control metadata before clearing or
copying anything. Only then are current values snapshotted. Prepare consumes
its captured frame and becomes ready for rollback separately. This prevents
one population's backup from overwriting a later population or another undo
log before that population has even prepared. Native private control storage,
valid and complete live populations, output-buffer separation and lifetime
remain explicit contracts. Ordinary versions are unchanged.

Native population adapters remain staged exceptions. The focused KVM case
uses a private allocation list and a second independent scalar population;
it does not establish whole-image layout coverage.

`ComponentVersion.prepare_layout_update` tries CO-RE and static side fields
before preparing an explicitly supplied owned epoch. `layout_types.cpp` compares
requested original/target named source records, including unaccessed members.
With `--btf OLD.btf NEW.btf`, the shared source/BTF matcher also checks their
complete native descriptions and returns the same layout hashes used by the
migration generator. The Python orchestration passes IR to existing compiler
tools; it emits no program bodies. A scope with no changed selected type keeps
its candidate IR without invoking BPF-only field transforms. Unchanged Native
components can therefore join a publication with changed-layout components;
missing declared meaning changes still refuse after all scopes are considered. A same-offset representation change cannot
be mistaken for a successful empty relocation. `epoch.meaning_changes` names
explicit meaning conversions that require the supplied owned epoch even when
the source layouts and BTF hashes are identical. Structural equality is kept
as `layout_strategy`, not treated as a proof of equal meaning. An enum-value
correspondence can convert such a state and invert its current values through
the existing BTF generator; source semantics and complete users remain caller
contracts. Unsupported field uses can
advance to a complete owned epoch; compiler crashes, malformed IR and backend
failures cannot. An epoch discards tentative old-layout relocations in every
component and returns the requested IR plus generated migration callback objects.
Without a version's `types` map, preparation invokes `layout-types --discover`
with the supplied old/new BTF. It discovers changed retained named structs in
the supplied source modules, using the existing BTF layout hashes and checking
their source descriptions. The index is built once per module. Pointer holders
retain nominal pointee identities in those hashes; a changed named pointee is
a separate candidate. Explicit migration reports seed renamed type pairs.
Unmatched new/removed named records and ambiguous changed names refuse this
mode, rather than silently becoming an empty list of changes. An unchanged
set of differently shaped C records with one spelling remains unchanged.
A source alignment or member-contract change can leave BTF sizes and offsets
unchanged. Such unsupported changes refuse in both modes; matching BTF bytes
alone do not establish the stronger source contract. Explicit `types` maps
keep their selected-scope behavior. Automatic mode needs
complete modules for the intended version and matching BTF; it neither finds
missing source units nor discovers anonymous/opaque state, ownership or live
populations. The same CO-RE, side-field, then supplied-epoch order follows.
The caller compiles the returned ordinary versions and publishes all source
users together. Requested types, complete users, population lifetime and
conversion meaning remain explicit contracts. `runtime/link/object_side.h` now supplies Native first-use allocation and
object-free hooks over Linux livepatch shadow storage. An owner caches the side
pointer for direct ordinary access; compatible versions keep current values,
failed construction publishes nothing, and incompatible size/generation reuse
refuses. All cache users must drain before removal; callback code must outlive
its objects and cannot sleep under the shadow spinlock. This API neither
rewrites field accesses nor discovers Linux lifetime hooks. Automatic dynamic
side-field preparation remains unsupported. See `runtime/link/component_version.md`.

`migrate build-object-fields OUTPUT` builds `object_fields.cpp`.
`ComponentVersion.prepare_object_fields` lowers a declared owner's cached opaque
data slot, generates a direct-call Native initialization helper and returns its
physical field report and IR. Retained fields stay in the original allocation;
added integer fields use the cached view. Volatile/atomic ordering survives and
stale logical alias metadata is discarded. It refuses unaccounted state views,
escapes, representation changes and incompatible interfaces. Native first-use,
free, complete users and quietness remain owner contracts; ordinary methods get
no helper or check. This is explicit source/owner preparation, not general Linux
lifetime discovery or new pointer trust. See `runtime/link/component_version.md`.

For ordered preparation, `prepare_layout_update` accepts `object_fields` on a
version: `{source_type: {owner, data_field, initializer, defaults}}`. Each cached
record needs offset-only or added-integer classification. For offset-only
records the slot retains its original pointer, Native accesses use live offsets
and BPF emits standard CO-RE. The report has zero `side_bytes`, empty `storage`
and a null `initializer`: no constructor or owner first-use change is needed.
Other changed static records in that
source scope continue through the static CO-RE and side-field passes, retaining
the cached views. Cached/static additions and offset changes can share a Native source scope
without a BPF target pipeline; BPF's existing access intrinsics still receive
upstream lowering. Cached-view lowering handles retained offsets and side
storage together before the supplied owned epoch. Added volatile integers retain their ordering;
retained representation/qualifier or meaning changes still require migration.
Unsupported views discard tentative output and use the epoch; compiler errors
never become a successful fallback. General owner/source/lifetime discovery
and complete Linux owner adoption remain unfinished. The ordinary CO-RE pass
can discover offset-only opaque slots without these descriptors: matching
old/new source functions bind the same owner argument, slot and named payload.
Several slots and an offset-zero slot can retain aliases to the same allocation.
The owner layout remains unchanged, no side initializer is inferred, and the
resulting code still needs its ordinary tier checks. Unknown payload escapes,
added fields and representation changes retain their existing policy path.
After argument and global rebasing, remaining typed locals, record GEPs and result interfaces
are checked for a completed rewrite. An unnamed direct cast cannot keep candidate
offsets beside relocated accesses. Unaccounted views select the owned epoch;
this is layout compatibility, separate from code compilation and program tiers.

`ComponentVersion.build_layout(component, original_ir, new_ir, image=...,
work=..., out=...)` runs `core_fields.cpp`, then `side_fields.cpp`, then the
native storage binder and the existing component packager. Original IR and
the image BTF describe the running allocation. Both transforms share source
record/access discovery and the original writer collector in `field_records.h`.
`migrate build-layout-fields DIRECTORY` builds the four compiler tools.

`core_fields.cpp` handles scalar accesses and retained pointer loads in named
static records and record arguments
with the same fields at changed offsets. BPF emits standard preserve-access
intrinsics and runs LLVM's upstream O0 pipeline to produce CO-RE relocation
constants. Native IR uses direct addresses at the live offsets, keeps its
source symbol binding and needs no BPF target pipeline or accessor. libbpf resolves
them against live kernel/module BTF before verification. Only the original
allocation is imported; atomic/volatile instructions retain their ordering.
Added fields continue to the side-field pass. Representation changes and
escaping record addresses refuse preparation; the general owned-type epoch
still needs complete users and populations. These static cases do not complete
dynamic object lifetime support.

For record arguments, `pointer_core.h` retains the original native pointer type
on the function and its parameter variables, preserving annotations and
qualifiers. The changed type describes standard preserve-access intrinsics;
complete integer loads/stores/atomics and pointer loads are relocated. Original
pointer NULL tests remain. Representation changes, escapes, added/removed fields, ABI or
qualifier changes and missing source IR shapes refuse. Direct global record
arguments retain their matched kernel BTF object and type ID, including module
records. The program holds a module reference through the existing used-BTF
array; pointer trust, nullness and pointee checks keep their existing rules.
Both vmlinux and module-record CO-RE cases have separate Native oracle boots.
Pointer words inside native by-value records still require the earlier supported
vmlinux contracts. This is offset relocation, without object lifetime,
ownership or new field permissions.

`side_fields.cpp ORIGINAL_SOURCE.bc NEW_SOURCE.bc OUTPUT.bc REPORT.json`
handles added full-width integer fields in static struct objects. It matches
source member names and rewrites every retained access to the original native
object, including changed offsets; only additions become `.data.side.*`
integer cells. Atomic and volatile instructions retain their ordering. It
refuses escaping addresses, partial/aggregate accesses and changed retained
representations; unrelated unchanged globals do not block this class.
Unaccessed retained pointer and aggregate fields are allowed when their source
and IR types match in both versions. This includes unchanged qualifiers,
address spaces and complete nested layouts; source typedef aliases remain
aliases. These members stay in native storage. Both passes lower complete
integer field accesses and ordinary or volatile pointer loads. The pointer
load retains its IR type, volatility and source pointee description; no trust,
nonnull fact, lifetime or write authority is added. Pointee graphs and
qualifiers must match in the old and new field descriptions. Added pointer
fields, pointer stores, aggregate accesses, partial pointer reads and pointer
bits loaded through integer views remain unsupported. In particular, Clang 18
can turn `__atomic_load_n(pointer)!=NULL` into an integer atomic load; this pass
refuses that form rather than inventing pointer provenance. Existing integer
atomics retain their ordering. The
original source's writes are carried to the native storage binder, which emits
function BTF tags only after resolving the original allocation. The component
loader binds those tags to final `func_info` owners before verification.

`ComponentVersion.load(previous=old)` reuses the added-field maps before load;
retained fields are never copied into maps. The previous version can be
reopened from program pins; the loader recovers full DATASEC names from each
map's own BTF. Entry-link publication checks that common side fields share
one map across entries and operations methods, and across a same-layout update.
The key uses the final native
object symbol and field, within the loaded module, and map BTF checks scalar
representation. Existing program/module references retain static storage.
Dynamic objects still need compiler lowering and complete source-owner adoption
of the Native first-use/free hooks; this does not complete
the CO-RE, side-table, migration, refusal policy for arbitrary owned types.


`owned_components.cpp ORIGINAL_SOURCE.bc NATIVE.btf COMPONENTS.json OUTPUT.json`
connects the existing production ownership analysis to final component members.
It recomputes on original bodies, retaining all observed allocators/writers.
All owners must have the same set of containing components; identical private
copies then carry the fact in each holder. Partially overlapping owner sets
remain unresolved. Its native BTF version and original source owners accompany
each component, and an owned publication joins all holders in one type record.
Unknown ownership stays
unknown, and no verifier permission or live-object inventory follows from a
catalog entry. `Components.with_owned_types`, `owned_publication` and
`ComponentVersion.build_owned_epoch` use these facts for explicit epoch
preparation; population/lifetime and source-equivalence contracts remain
separate. This does not complete the general owned-type layout policy.

`source_population.cpp` is a Clang frontend plugin named
`ebpfos-source-population`. Its first plugin argument is an output JSON path.
It discovers main-file named C records with at least two fields, using their
C declarations before LLVM merges equal physical shapes. The initial class
requires private static mutable objects, integer fields and no pointer,
embedded, local or public population. A second optional plugin argument writes
a source variant that exchanges the largest equal-size/equal-alignment field
pair; it requires separate field declarations and edits no function body.
Named and zero initializers retain their meanings; other positional
initializers refuse the source variant.
`python3 -m runtime.link.source_populations` runs the plugin with configured
archive recipes, retaining missing-source and non-C members explicitly. A
fallback source root can supply frozen C files omitted from the source SDK.

`nominal_population.cpp SOURCE.bc SOURCE_RECORDS.json OUTPUT.json` checks the
actual LLVM allocation and all uses of each candidate, matching C/debug
declaration identities and member names rather than the LLVM struct name.
Only field-contained accesses and an actual full-object memset intrinsic are
accepted by this initial reader; escaping addresses, cross-field accesses,
partial fills and assembly references refuse. These are source/IR candidates,
not layout-epoch admissions. The source-user planner also requires every
recorded C user, including users absent from the optimized IR, to have a
complete final-image link unit. Execution context, epoch-specific storage
bindings, differential contracts and real kernel migration remain separate
obligations. [Nominal discovery analysis/CSVs](../../../experiments/v-linking/nominal-layout-20261027/analysis.md)
retain the whole configured C scan and its production-layout refusal.

`append_layout.cpp` handles an argument-owned record with one unsigned prefix
or tail addition. It checks both BTF layouts and source debug members. Tail
addition preserves memory operations; a prefix relocates constant-offset scalar
loads/stores to the retained fields' new addresses. Every retained field keeps
its type and extent and has the same displacement. Closed direct calls retain
the complete object base so callees relocate their accesses exactly once.
Prefix relayout refuses escaping/pointer-valued uses, dynamic addresses and
unclosed calls. Allocated/by-value/embedded users needing another relayout refuse. The input
must supply the argument-owned typed closure; this is not general origin or
kernel-wide layout-user discovery. Both member order and offsets follow new BTF.
`typed_migration.cpp` generates C with actual record parameters and member
selectors from BTF for pointer-free retained values and one explicitly defaulted
addition. Retained arrays/records with changed field order or extents are matched recursively
and emitted as named integer-leaf assignments with offset assertions; unchanged
representations keep whole-member copies. Reverse copies retained current values.
Caller-owned storage must be disjoint and
stable. This is a supported narrow conversion, not arbitrary source relayout
or object/reference discovery.

`typed_migration.cpp --require-null-pointers` retains the legacy command spelling
for nested records with bitfields and pointer fields. It derives pointer width
from each input ELF's ABI and matches retained member shapes. Generated C copies
unchanged pointer fields, integers and arrays, and assigns bitfields through
their C members. Both NULL and non-NULL references keep their values in both
directions; the caller keeps their referenced objects live and stable. Job 60
on phobos (repository c96523eef6, kernel 8d31d6752) passed 128 forward/reverse
copies in both host and Native KVM controls using the persistent tree. This
value copy does not rebase pointers into moved source objects. Contained-object
rebasing remains the separate graph migration protocol. Reverse has no
added-field default check. Both generators emit rt_migration_state_init,
rt_migrate_forward_state and rt_migrate_reverse_state. The allocation owner
keeps one rt_migration_state cell per object and conversion generation, initializes
it at object birth, retains it across rollback/reapplication, and releases it
with that object. Reverse saves the current added value after conversion;
forward restores that saved value while copying current retained fields. State
selection follows the owner's object identity, not a reused payload address.
Jobs 64/65 on repository 036a3030eb passed 256 forward/reverse/reapply copies
per generator in host and Native KVM controls with three independent cells
and object-state reinitialization. These are generated-value controls, not
live-population or eBPF admission evidence.
The existing two-parameter forward/reverse functions remain one-shot value
conversions; reverse intentionally discards added state. Population adapters
must wire the stateful API to their actual object lifetimes before they can
claim preservation across live rollback. No allocation discovery or automatic
population adoption follows from this generator API. The historical
[exec-container report](../../../archive/experiments/rt-component-runtime/binprm-layout-analysis.md)
describes the older NULL-only policy, not the current generator.

[RT's KVM analysis/CSVs](../../../archive/experiments/rt-component-runtime/layout-analysis.md)
compile both tools' output through the project pipeline and execute live
min/max migration, checked inverse and rollback in separate native/eBPF guests.
The tail measurement retains the original LLVM memory operations; actual
old/new BTF calls and storage strides differ. The [moved-field differential](../../../archive/experiments/rt-component-runtime/prefix-analysis.md)
additionally places the new field first, moves all 37 original Linux accesses
eight bytes, and matches a separate native reference that runs the unmodified
original algorithm. Migration, checked reversal and cancellation are compiled
eBPF. The existing LLVM emitter below is unchanged. Host output alone remains insufficient evidence of execution.

`version_pass.cpp` reads old/new BTF through libbpf and emits
`gm_migrate_generated` as LLVM bitcode. It copies unchanged byte-aligned
fields at their declared destination offsets and initializes added fields. Pure
reorders need no added field; unchanged layouts and unsupported field changes
are refused. An explicit `--field-rename OLD=NEW` declaration retains an
equal-type, equal-width field under a fresh spelling, with or without a reorder.
Declarations must be one-to-one: unknown names, duplicate sources/destinations,
unchanged spellings, a surviving old spelling, and a destination already used
in the old layout are refused. A mapped destination is retained, not an
addition eligible for a default. BTF does not infer semantic identity: the
update contract must justify each declared rename. The report records old/new
names, offsets and widths; reverse projection preserves the current renamed
values. Undeclared width/type changes, tag changes, deletions and bitfields
remain refused unless an explicit policy below handles them.

`--field-enum FIELD=OLD_NAME:NEW_NAME,...` declares a reversible enum
representation change. Names resolve through the actual BTF enum or enum64,
including its width and signedness; typedefs are allowed, qualifiers and tags
are not discarded. Every named value in both enums needs an explicit pair.
Aliases are allowed when equal source values map to equal destination values
and conversely; conflicting aliases or many-to-one numeric mappings refuse
preparation. No semantic correspondence is inferred from numeric equality.
The declared update contract supplies that meaning. Nested paths and fixed-array
wildcards work with `--field-paths`, and an enum field may also be renamed.
It cannot also be widened, removed or preserved.

The LLVM generator checks every current enum against the declared domain
before any destination store, in both directions. Unknown values return
`-EINVAL`; ordinary source functions gain no check or call. Conversion stores
the matching destination representation. Reverse conversion maps current
values and combines with the existing checked integer narrowing; it does not
restore an old success snapshot. The report records exact value bits, widths
and source/destination enumerator names. This runs through the same BPF
population builder and entry-link epoch as scalar conversion. Focused KVM
uses a separate Native oracle, Native ordinary versions and source adapters,
and either Native or verified conversion callbacks; it supplies no general
ownership, population or lifetime proof.

`--field-preserve FIELD` declares unchanged live state that stays at its original
address. The old/new member must keep its name, offset, extent and BTF type;
rename, widening and removal declarations cannot also select it. In this mode
all managed fields must be plain full-width integers or explicitly converted
enums; pointer, lock, list and reference-bearing members must be declared preserved rather than copied.
The converter omits preserved members and zeros their holes in **temporary**
records. It does not read those fields or transfer any reference. The report
records `preserved_in_place`; the layout header emits sorted
`GM_PRESERVED_RANGES` and `GM_PRESERVED_COUNT` data.

A source adapter must install those ranges in `rt_epoch_snapshot.preserved`
and `preserved_count`. The shared native helper validates the ranges once at
snapshot begin, clears temporary holes, and copies only their complement
when preparing, committing or restoring. This helper keeps one fixed record
stride; layouts with different extents need another capacity-aware adapter or
are refused. The source allocator must provide space for the target layout.
A whole-record commit is invalid:
it would replace live state with the temporary zeros. Ordinary object calls
are unchanged. A protected-page host diagnostic catches reads and writes
through excluded storage; the KVM population uses actual linked lists,
spinlocks, reference counts and non-null owner pointers across migration,
rollback and object lifetime changes. Native adapters remain staged exceptions.
The update contract must establish unchanged meaning and valid aliases for
preserved fields. Pointers into moved fields need another migration; this
option never rebases them. Neither BTF shape matching nor this frame discipline
establishes complete users, ownership or arbitrary reference-graph migration.

`--field-remove OLD_FIELD` declares a removed full-width plain integer,
absent from the destination. Qualifiers/tags, character/boolean encodings,
enums, pointers, arrays, records and bitfields are refused; removal cannot be
combined with rename/widen of the same member. The update contract must prove
discardability; an integer may still encode an owned handle or pending progress.
When reverse output is requested, each removed field needs exactly one
`--reverse-field-default FIELD=DECIMAL`, checked against the old integer range.
Reverse uses current retained values and recreates removed fields at their
old offsets with those defaults; it does not restore obsolete snapshot values.
This is not a bytewise inverse or a semantic deletion/rollback proof.

`--field-widen OLD_FIELD` declares retained full-width integer identity with
a strictly larger8/16/32/64-bit representation and unchanged signedness.
Typedefs are permitted; qualifiers, tags, character/boolean encodings, enums,
pointers, arrays and records are refused. C++ emits zero/sign extension from
BTF signedness, preserving the mathematical integer value. Rename declarations
may independently name the destination. Reverse projection checks every current
widened value before any target write: `extend(truncate(value)) == value` must
hold for every widened member. Otherwise it returns`-22`, leaving the target
unchanged. This partial inverse does not permit unconditional rollback after
the new implementation creates an unrepresentable old value. An update contract
must establish that invariant or supply another abstraction-preserving migration.

An added full-width BTF integer can have a declared constant default:
`--field-default NAME=DECIMAL` (repeat for different fields). The C++ compiler
checks signedness, width (1/2/4/8 bytes), and boolean range before emitting an
unaligned LLVM integer store at the BTF offset. Duplicate names, retained or
missing fields, malformed/out-of-range values, pointers, arrays, records,
enums and bitfields are refused. Unspecified additions and padding retain
the prior zero initialization. The report records each explicit declaration.
BTF cannot determine which default preserves a component's abstract state;
that remains a contract obligation. Reverse projection omits additions as
before and does not restore a default over a current retained field.

For a supported addition or retained-field reorder, optional `--reverse-llvm-out OUTPUT.bc`
also emits `gm_migrate_reverse_generated`: it projects the **current**
retained field values from the new layout back to their old offsets, zeros
target padding, and omits the additions. The report names every omitted field.
This is not a bytewise inverse or a semantic deletion policy. Switching back
still requires an abstraction argument for dropping those fields; all old
restrictions on undeclared deletion, unsupported types and bitfields remain
in force. Declared removals use the reverse recreation policy above.

Build with `build-version-pass.sh OUTPUT`. Test with
`python3 test_version_pass.py OUTPUT`. Native execution in this test is a
host diagnostic of the generated algorithm; end-state migration must be
compiled to eBPF and admitted with its complete runtime closure.

The caller must establish allocation extents, object identity and lifetime.
The component runtime must quiesce every function touching the changed type,
migrate all live objects, publish one layout version, and roll back on failure.
This compiler alone establishes none of those runtime obligations.

[Retained-value argument](../../../docs/idioms/migration-values.md) states a
conditional byte/frame induction for arbitrary finite valid layouts and the
integer widening/reverse domain. Symbolic tests check39 lemma negations and
five missing-premise counterexamples. Their correspondence to this emitter is
manual: no whole-compiler proof, generated-LLVM translation validation, live
reference migration, abstract-state equivalence or switching proof follows.

The M2 [migration prerequisite](../../../docs/idioms/component-switching.md#admitted-migration-prerequisite-2026-10-07)
stock-admits its generated canonical `chacha_state` copy/default body in a
private-allocation caller. Separate four-vCPU native/eBPF guests match 768
returns and complete post-states. This is an addition-only migration pilot,
not live-object migration or component switching. A subsequent projection
pilot changes the migrated retained state before projecting it back, matching
768 more returns/full post-states with zero differences; it is not a switch.
Reproduce with:

```sh
python3 experiments/m2-busybox-set/run-migration-closure.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --out results/m2-migration-closure-20261007
```

That test image supports syscall test-run; the canonical configuration only
loads the same object. The command records both actual image identities.
Add `--round-trip` and use a new `--out` directory to reproduce the reverse
projection pilot. Its raw results are
`results/m2-reverse-migration-20261007.tar.gz`.

Native arena migration/accessor routes have been removed. Their recorded
measurements remain in `archive/history/`; see [design](../../../docs/design.md).

The pure-reorder prerequisite swaps the two retained canonical `minmax_sample`
fields without an addition/removal. The canonical stock verifier admits the
same final program (2,796 analyzed instructions); separate four-vCPU native
and eBPF guests match 768 returns/complete post-states with zero differences.
There are 384 forward snapshots and 384 reverse requests after changing current
retained values (160 valid, 224 invalid). The report independently checks all
240 allocation bytes. Add `--reorder` with a fresh output directory; raw:
`results/m2-reorder-migration-20261007.tar.gz`. The earlier additive forward
and reverse bitcode remains byte-identical. This is a private migration
prerequisite, not a source-function admission or a concurrent component switch.

The declared-default prerequisite uses the same saved canonical `chacha_state`
and adds `migration_epoch=18364758544493064720` (eight distinct nonzero bytes).
Add `--nonzero-default`, with or without `--round-trip`. Both closed private
callers pass canonical stock admission; separate four-vCPU native/eBPF guests
match 768 cases per caller, including complete post-states and invalid requests.
The round-trip caller checks the whole forward allocation before mutating it,
so later writes cannot hide a wrong initialization. The report independently
checks every final allocation byte. Raw:
`results/m2-declared-default-forward-20261007.tar.gz` and
`results/m2-declared-default-round-trip-20261007.tar.gz`.

The renamed/reordered prerequisite adds explicit `t=ticks`, `v=value`
identities to canonical `minmax_sample` without changing the already tested
reorder geometry. Use `--rename` instead of `--reorder`. Its final forward and
reverse IR are byte-identical to the prior final reorder; the BTF version and
identity declarations differ. Canonical and testbed stock KVM admission use
2,796 analyzed instructions; separate four-vCPU native-algorithm/eBPF guests
match768 cases and complete post-states, zero differences. Raw:
`results/m2-renamed-migration-20261007.tar.gz`. No source admission or live
component-switching proof follows.

The widening prerequisite uses the saved canonical `minmax_sample` BTF and
declares both unsigned32-bit fields retained as unsigned64-bit fields. Add
`--widen` with a fresh output directory. The same closed private program passes
canonical/testbed four-vCPU stock admission (3,325 analyzed instructions;
unchanged1,000,000 limit). Separate native-generated-algorithm/eBPF guests
match768 returns and forty-word post-states; an independent report reconstructs
all240 allocation bytes.384 forward snapshots,80 successful current-state
reverse projections,224 invalid extent/null/overlap requests and80
nonrepresentable current-value requests have zero differences. Rejections leave
the target unchanged, including when only the later member is out of range.
Host controls also cover signed/unsigned8→16/16→32/32→64 conversion extrema
and refusal cases. Prior non-widened rename forward/reverse bitcode reproduces
byte-for-byte. Raw:`results/m2-widen-migration-20261007.tar.gz`.
This is a generated migration prerequisite, not a source admission, native Linux
subsystem equivalence or a concurrent switch.

The declared-removal prerequisite retains canonical `minmax_sample.t`,
removes `v`, and recreates `v=2712847316` during reverse projection. Add
`--remove` with a fresh output directory. Its closed private caller passes
canonical/testbed four-vCPU stock admission (3,035 analyzed instructions;
unchanged1,000,000 limit). Separate native-generated-algorithm/eBPF guests
match768 returns and forty-word post-states, zero differences:384 forward
snapshots,160 valid reverse recreations using current retained values and224
invalid requests with unchanged target. The report independently reconstructs
all240 allocation bytes. Earlier widening forward/reverse IR are unchanged.
Raw:`results/m2-remove-migration-20261007.tar.gz`. Removing the actual Linux
minmax measurement field is not justified by this geometry test: the update
contract must prove that discarding a field and recreating its default each
preserve abstract state. No source admission or component-switching credit.


`value_relayout.cpp` handles named pointer-owned integer records/arrays and
complete static local record allocations, including changed extents. `value_layout.h` derives recursive retained
leaf correspondence from BTF; signedness/width, array counts and member identity
must match. The caller declares one new unsigned field by name. Constant memory
accesses must cover complete leaves which still occupy one contiguous group of
the same extent. The compiler keeps each load/store width and rearranges the
packed register bits, rather than splitting wide accesses. It updates local
construction, formal types, member order/offsets and debug fragments together.
Direct calls pass the unchanged complete object base to changed formals.
Globals, escapes, dynamic addresses, pointer-valued accesses, by-value signatures
and dynamic or multi-object local allocations are refused. This is a little-endian,
supplied typed closure; it is not arbitrary producer/user discovery.

[RT's packed-field KVM differential](../../../archive/experiments/rt-component-runtime/packed-analysis.md)
swaps Linux min/max sample fields with 51 original memory accesses, including
29 packed words. Both verified migration/reversal and cancellation match the
unmodified native algorithm. Prefix/tail regressions also pass. The actual source
IR retains every original access width; execution and host checks remain bounded
evidence, not a general proof over all layouts or concurrent atomic operations.


[RT's sample-growth differential](../../../archive/experiments/rt-component-runtime/growth-analysis.md)
grows sample storage and array stride from 8 to 16 bytes. The parent grows from
24 to 56 bytes, including the existing added field and reordered sample members.
BTF supplies separate source/destination strides for six retained integer leaves.
The source pass grows both complete static local sample allocations, keeps their
alignment, and changes exact lifetime start/end extents with their capacity.
Unknown lifetime sizes refuse. Original memory access widths remain unchanged;
trailing padding has no source-visible value in this closure. Forward migration
zeros destination padding, and reverse migration checks the added field before
writing. Escaped references, general allocators and by-value ABI changes remain
outside this supplied closure.

`contained_graph.cpp` handles one owned, by-value graph whose retained nested
layouts stay unchanged while one explicitly defaulted unsigned field is added
to its outer record. It enumerates BTF struct/array subobjects and pointer
leaves outside unions. A non-NULL typed graph pointer must equal the address
of a contained subobject of the declared pointee type which exists in both
layouts. Generated C validates those pointers before target stores and assigns
them to the corresponding actual destination member, preserving aliases,
cycles and pointer-to-pointer links. External and one-past typed graph references,
unsized arrays and qualified domains without contained targets remain unsupported.

Every retained union is copied once as its complete BTF storage extent. This
preserves nonzero numeric, pointer and function-pointer alternatives without
selecting an active member or clearing overlapping views. Anonymous unions use
their BTF offsets, so no full-size named alternative is required. Job 62 on repository ab1551ded3, Native kernel
8d31d6752, passed 128 forward/reverse copies on both host and KVM, including
nonzero numeric, object-pointer and function-pointer alternatives. No union
interior is inferred as a typed reference target. Union pointer values retain
their original referenced objects: the caller must keep those objects and their
aliases live through the destination generation. This storage copy does not
rebase internal union pointers or discover their active member; that ownership
and relocation protocol remains incomplete. The legacy --empty-unions option
still enables fixed empty records and flexible tails; it no longer zeros union
values. Named anonymous struct types are walked by their actual BTF IDs.
Reverse migration copies retained current values. The shared stateful API above
retains added values in caller-owned object/generation cells across reapplication. The caller supplies
disjoint stable roots and quiesced users; no escaped aliases or heap allocations
are discovered by this generator.

[RCU group KVM analysis and CSVs](../../../archive/experiments/rt-component-runtime/segcblist-layout-analysis.md)
cover 21 pointer fields in 416/424-byte records, both migration directions,
external-reference refusal, cancellation with old-version progress and partial
publication rollback. `test_contained_graph.py --tool /path/to/contained-graph`
checks cycles, aliases, pointer-to-pointer links, NULL, external/one-past/function
addresses and unsupported layouts on the host; those host checks establish no
verifier admission.

[Fair-scheduler layout analysis and CSVs](../../../archive/experiments/rt-component-runtime/fair-layout-analysis.md)
cover eight pointer fields, 65 scalars and four bytes of numeric union storage
in 640/704-byte records. Both directions, external references, reverse-default
refusal, cancellation with source progress and partial-publication rollback
match separate native/eBPF KVM. This moves the owned container; original Linux
runqueue/entity types stay unchanged. It supplies no live lock-transfer protocol.

[Timer layout KVM analysis/CSVs](../../../archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md)
extend the contained graph to 85 pointer leaves, 16 const scalar leaves and two
numeric union regions in 1664/1728-byte records. An anonymous numeric union may
sit beside a separate pointer: a complete offset-zero alternative supplies
its byte-copy address, without making that member a pointer-to-union target.
Const leaves must already match initialized destination values before any
store; they are never overwritten, and enclosing clears are omitted. Mutable
pointer cells are explicitly initialized before typed rebasing. Padding stays
in place for a graph with const leaves. Const pointer cells remain unsupported.

Above 32 pointer leaves, the generator emits a separate complete preflight and
straight-line copy subprograms of at most 16 leaves, retaining typed root
arguments. This repairs an observed BPF stack overflow without limiting graph
work. The public migrator retains its own NULL checks: a callee's refusal does
not refine the caller's pointer state. The complete generated runtime admits
under unchanged limits and executes forward/reverse migration, cancellation
and publication rollback in separate native/eBPF KVM. Fair/RCU generated C
remains byte-identical; host controls add nonzero immutable values, mismatches,
large cyclic graphs and NULL roots. No general immutable-object construction,
external-alias discovery or live timer callback transfer is established.

[VMA layout analysis and CSVs](../../../archive/experiments/rt-component-runtime/vma-layout-analysis.md)
extend this to a 2944/3008-byte owned graph with seven named integer bitfields.
Retained bitfields use typed C assignments, with their width and underlying
BTF type unchanged; read-only bitfields must already agree. There is no address
or pointer target for a bitfield. Under the explicit empty-value policy, empty
C records contribute no value bytes or pointer targets, and the fixed flexible
tail contributes no payload. Qualified pointer types remain in the generated C;
a non-NULL qualified pointer with no matching contained target refuses before
stores. No pointer bits are copied as numeric storage.

`test_bitfield_graph.py --tool TOOL --previous-tool OLD_TOOL` checks signed and
unsigned bitfields, a read-only bitfield, complete anonymous numeric storage,
empty records, reverse defaults and non-NULL qualified-pointer refusal on the
host. These controls do not establish admission, reachability or live Linux
object ownership. The actual VMA KVM evidence is reported separately.

`--owned-references` adds rebasing for a closed owned graph's ordinary void
references and RCU-qualified object references. Each value must equal an actual
retained addressable subobject; generated C constructs the corresponding target
address with its actual field type. RCU tags remain on fields/stores, and other
address spaces and nested pointer qualifications remain distinct. Mutable void
references exclude const targets; const void references can retain them. All
aliases, root stability and quiescence remain caller obligations. This mode
supplies no general RCU lifetime transfer or escaped-reference discovery.
Default behavior remains conservative and preserves the preceding generated C.

Graphs over 512 leaves share bounded sixteen-leaf functions between validation
and copying phases. Every validation call completes before the first copying
call. This avoids a measured 704-byte combined-stack rejection without adding
a second complete helper inventory, removing a target or changing verifier
limits. [Signal/child-wait KVM analysis and CSVs](../../../archive/experiments/rt-component-runtime/signal-layout-analysis.md)
cover 326 pointer leaves in 5952/6016-byte records, actual void/RCU rebasing,
external refusals, cancellation and publication rollback. The complete runtime
admits at 342980 processed instructions. `test_owned_void_graph.py --tool TOOL
--previous-tool OLD_TOOL` adds host round trips, const/address-space exclusions
and a final invalid pointer after hundreds of scalars; all preflight refusals
leave the destination unchanged. These finite controls are not a general
ownership or migration proof.


The [VMA protection layout measurement](../../../archive/experiments/rt-component-runtime/protection-layout-analysis.md)
finds that a const view of an anonymous numeric union does not make its whole
mutable enclosing object immutable. When BTF supplies a named, complete,
offset-zero, pointer-free member without any const subobject, the generator
copies through that writable C member. It never casts away const. Genuinely
const enclosing objects, const-only alternatives and incomplete writable
covers retain pre-store equality checks. Pointer-containing unions retain
their existing restrictions. The actual VMA flags and inode link-count covers
change; all 195 pointer domains remain. `test_mutable_union_graph.py --tool
TOOL --previous-tool OLD_TOOL` diagnoses valid copies versus the old refusal,
const/partial-cover/external-reference controls and inverse defaults on the
host. The linked KVM measurement supplies execution evidence.

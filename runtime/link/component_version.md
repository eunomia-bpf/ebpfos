# Component versions

`runtime.link.api` exposes `Components`, `ComponentVersion`, `ComponentLink`
and `ComponentRuleLink`.
`tools/rt.py components` is their command interface. Discovery forms the catalog
from one function per component, joining inline holders and callers of
unpatchable or `noinstr` bodies. See [components](../../docs/design/components.md) and
[linking](../../docs/design/linking.md) for the complete target interface.

The BPF-object loader implements global entry links and verified cgroup rules
for syscall entry points. Native descriptors and verified members can share
one object. Operations maps supply per-object binding for the supported creation paths.
The lifetime controls use real files, inodes and sockets. Scheduler-class
consumers still require their own execution coverage.
The [execution report and CSVs](../../archive/experiments/rt-linking/component-objects-20261027/analysis.md)
cover an automatically discovered, two-method scalar fixture. The Linux catalog
continues to report zero replaceable components until owned types and final
entry/inline coverage are complete.

`Components.open(path)` reads an explicit compiler-produced catalog.
The former seed, dominance and Kconfig discovery interface is removed.
`components discover --ir SOURCE.bc --image VMLINUX --work WORK --out CATALOG`
uses the shared reader. It also records eligible constant operations tables
and their named method fields.
Catalog type observations describe dependencies; they do not establish write
permission, owned types or layout-change compatibility.

The catalog's `imports` also retain direct calls to external LLVM declarations
and declared operations-table methods whose bodies are absent from the image.
`declaration_imports` lists that subset; LLVM intrinsics are excluded. These
names describe dependencies that still need a binding, not verified providers
or complete closure. `call_sites` counts defined direct calls, external direct
calls, intrinsics, assembly, aliases and indirect calls (absent classes have no
entry). The same fields are available through the library and `components list`.

## Object and library

One ELF object contains one program per entry point. Its program sections
are `component/<source entry symbol>`. Root program names and ELF order may
vary. The library opens a dynamic libbpf skeleton, requires every entry program
and every member's BTF function, and records entries in sorted source-name
order. Internal members are subprograms reached by ordinary direct BPF calls.
An object that still gives an internal member a program is refused.
`load()` invokes the upstream verifier/JIT for
verified members; it does not activate the version. Verified members carry
the existing component-program flag and BTF target information. This adds nothing to the version's call path.

### Safe publication

`ebpfos publish DIR --scope pid --pid PID --policy safe` selects the same
policy as `ComponentVersion(..., policy='safe')`. The default remains
`livepatch`. Use a matching component library and kernel for safe publication.

For shared field writes, use the [compiler's load table](../../tools/componentizer/idioms/field-write-table.md)
from the matching kernel build. Pass the file produced by `--load-table`
with `--safe --field-requests load.tsv`, or call
`version.load(field_requests=path)` on a safe version. The tab-separated
columns are `function`, `btf_id`, `offset` and `size`. Offsets and sizes
are in bytes. Use the source name of the function that performs the store.
The loader binds these requests to each entry's final function order
after relocation. An entry excludes rows for absent functions. Naming a
caller does not request writes for its callees.

The running kernel still requires an eligible pointer and a matching boot
grant for every shared field write. A request cannot enlarge the object
or authorize a field on its own. A function can combine requests from its
own object tags and table rows. If two functions write the same field,
each needs its own request. When several entries reach the same writer,
one source row follows that writer into each entry.

Before loading any entry, the library reports trusted entries separately and
inspects relocated calls and callback references in each remaining BPF entry,
including those in nested subprograms. A local target must start at a recorded
function boundary and belong to the component's BPF members. A trusted flag,
native member, extra program or unlisted local target prevents publication.
The loader reports the entry, instruction index, caller and target for each
conflicting edge. C callers can read
`rt_component_version_boundary_report(version)` before closing the version.

The verifier checks external calls in every safe program, including nested
functions and callbacks. Registered vmlinux kfuncs need permission for the
program. Other vmlinux calls require a kernel blocking, lock or reference
primitive contract. The existing sleepability, pairing and field-write rules
still apply. A component declaration cannot grant permission. A register
call needs a resident function identity and the same permission and effects
as a direct call. Registered targets also need the native calling convention.
A callback field prototype or mutable program array cannot prove identity.
The verifier reports direct violations together. It checks register calls
when it reaches their instruction with a concrete register state. Relocation
or malformed programs can fail before either report.

`rt components load --ir BPF.bc --work WORK --out VERSION.o` packages existing
compiler-produced BPF IR before loading it. `--prepare-only` builds and inspects
without loading. `ComponentVersion.build(component, ir, work=..., out=...)`
is the library operation. The LLVM packager retains the existing ABI entry
programs, records explicit `entry_bindings` from source names to final native
symbols, removes internal descriptor roots, promotes member bodies to global
subprograms and preserves their argument annotations. It does not infer new
pointer authority or fabricate bodies missing from the input IR. Operations
map markers are generated for BPF and Native objects alike. The loader gets
the actual structure and callback prototypes from the running BTF; named
fields are resolved there, rather than treating LLVM indices as C members.
The table-use reader retains refusals for address comparisons and escapes.

`version.programs()` lists entries; `version.members()` and
`version.verification()` report all members and actual BTF global/static
linkage. `components load/list` include these counts. Static members in an
existing object remain counted as caller-context fallback. A frozen metadata
map preserves counts across pin/reopen and is never read on a component's call
path. Native internal members are recorded in BTF tags and checked against
their source module's BTF; they remain unverified exceptions.

The current upstream verifier checks global subprograms independently once
per entry-program load. It does not share a content cache between those loads:
`cross_program_verifier_cache` is false. Shared global bodies in one ELF object
do not by themselves establish one verification or one JIT copy per object.

Linux source compilation, the existing differential contracts, closure and
shared/owned-type checks, and final inline-unit preparation must precede
publication. The scalar fixture's source contracts are checked before the KVM
run. These checks are not yet integrated into the general object-loading API;
an arbitrary ELF object and catalog are not sufficient evidence of a safe
Linux component replacement. The kernel retains its BTF/ABI, permission and
context checks on link creation/update.

```python
from runtime.link.api import Components, ComponentVersion

component = Components.open('catalog.json.gz').get('operations:example_ops')
with ComponentVersion(component, 'version.o') as version:
    version.load(logs='/var/tmp/component-logs')
    version.pin('/sys/fs/bpf/example_v1')
    with version.bind(scope='global', module='example_provider') as link:
        link.pin('/sys/fs/bpf/example_link')
        print(link.info())
```

Omit `module` for vmlinux targets. Use
`version.bind(scope='cgroup', cgroup='/sys/fs/cgroup/example')` for cgroup v2
syscall selection. This now creates a verified cgroup-ancestry predicate and
an ordinary rule link. Its version has no cgroup attachment. Move, fork, exec
and policy changes rearm the task's first-use resolver at a syscall boundary.
For child overrides, use one rule selecting among prepared sets. Independent
rules may share bindings in disjoint cgroup subtrees; equal or ancestor/descendant
scopes with overlapping bindings refuse. Provider BTF scope is retained for
vmlinux and module targets. The returned `ComponentRuleLink.info()`
reports the policy program ID, epoch, prepared-set count and detach state.
Its `update(program_fd, expected=old_program_fd)` changes the verified policy.
The prepared version catalog stays immutable. Global `ComponentLink` objects
keep their program-array updates and listing interface.

`version.bind(epoch=True)` requires global scope. A PID, cgroup or object
scope returns `EOPNOTSUPP` before creating a link. Libraries without process
binding can still inspect component objects. They return `EOPNOTSUPP` for
PID binding. Selecting `safe` still requires library support for that policy.

A version owns its program fds; a link owns
one multi-target `bpf_link` fd. Closing Python/C owners closes those fds. Pins
retain them independently. Reopen a version with `pinned=True`, or a link with
`ComponentLink.open(pin)`. `link.update(version, expected=previous)` passes the
complete ordered program arrays through BPF_LINK_UPDATE. A stale expected
version refuses without changing the active generation. `unlink(pin=...)`
detaches the link and removes its pin. Closing the last unpinned link also
restores the original native targets. BPF retirement can outlive the creator;
module cleanup must wait for stock reference retirement.

The C API is [component_version.h](component_version.h), implemented with
upstream libbpf in [component_version.c](component_version.c). Functions return
negative errno values (or a nonnegative fd); owners must call close. Build
with `build_library(work, kernel_source=...)` against the matching kernel SDK,
or supply an already built library using `RT_COMPONENT_LIBRARY` or `--library`.
Rebuilding atomically replaces the shared library file so existing mappings
remain valid. The libbpf changes are in kernel commit
`0c22eaa5c537fcd7f02548e9c27b3c49866fefa6` (global) and
`e1ad80cf63661e453a0d6bb979d59c2ab31bbb80` (cgroup).

## Command

The command lists component catalogs and manages versions and
links. All examples use the same catalog component. Mount bpffs first.

```sh
python3 tools/rt.py components list --catalog catalog.json.gz
python3 tools/rt.py components load --catalog catalog.json.gz --component operations:example_ops --object version.o --pin /sys/fs/bpf/example_v1
python3 tools/rt.py components bind --catalog catalog.json.gz --component operations:example_ops --version-pin /sys/fs/bpf/example_v1 --scope global --module example_provider --pin /sys/fs/bpf/example_link
python3 tools/rt.py components list --link-pin /sys/fs/bpf/example_link
python3 tools/rt.py components update --catalog catalog.json.gz --component operations:example_ops --version-pin /sys/fs/bpf/example_v2 --expected-version-pin /sys/fs/bpf/example_v1 --link-pin /sys/fs/bpf/example_link
python3 tools/rt.py components unlink --link-pin /sys/fs/bpf/example_link
python3 tools/rt.py components unload --catalog catalog.json.gz --component operations:example_ops --version-pin /sys/fs/bpf/example_v1
```

For cgroup binding, replace `--scope global --module example_provider` with
`--scope cgroup --cgroup /sys/fs/cgroup/example`, and use a syscall-entry
component. Load `example_v2` before update. `link` is the global spelling of `bind`.
`list --catalog ... --component ... --version-pin ...` inspects pinned programs.
Commands return JSON, including real program/link IDs and libbpf version;
errors retain errno in stderr JSON. Failed pin creation removes only the new
partial directory and preserves any existing directory.

The earlier `Session` API remains for frozen historical image replays. New
component versions use the BPF API above.

## Native members

A `component.native/<member>/<module:function>` program section is a descriptor
of resident native code built from source. Use `vmlinux:function` for a core
function. The actual native program is loaded by libbpf with its source BTF and
zero bytecode instructions; its ELF root is not an invocation adapter. The
kernel requires privilege and retains references to the source code and BTF.
Native members remain unverified staged exceptions, reported by
`programs()[i]['staged']` and the command's `staged_native` count. A component
object may mix native descriptors with verified `component/<member>` programs.
All entries still create/update as one link transaction.

Existing descriptor objects can still name a previously installed resident
version. The source build and installation path below can create it through
the same library and command. The original implementation is restored
by detach or final close. Existing source, ABI, closure and shared-type
obligations still precede publication; a native descriptor is not verifier or
source-contract evidence. The [native/mixed fixture report and CSVs](../../archive/experiments/rt-linking/component-native-20261027/analysis.md)
include the actual differential-checker interface refusal, bounded execution
evidence and staged program counts. Libbpf support is in kernel commit
`249f9678d023b284ea496e497259633b0aeca620`.

## Building a native component from source

`NativeComponent` in `runtime.link.api` packages the existing native source
compiler's complete member receipt into one BPF object. LLVM emits the native
descriptors and operations-map markers; libbpf reads the actual Linux table
layout when loading. The bundle contains `native.ko`, `version.o` and
`native.json`. All its members are staged native exceptions, with no verifier
proof. This does not establish the pending source, shared-type, owned-layout or
final inline/entry obligations for arbitrary Linux components.

A source description records `source_tree`, `build`, `module` and
`translation_units`, each with a `source` and saved Kbuild `recipe` path.
Paths are relative to the description. Optional `native_ir`, `imports`,
`extra_symbols` and `pahole` select the existing compiler inputs. Every member
and entry must have a source body in the resulting module. Existing compiler
refusals for missing definitions, private storage/imports and unsupported source
ABIs remain. Saved LTO conversion/link commands retain their flags; objtool
runs once on the final combined module through ordinary Kbuild.

```python
from runtime.link.api import NativeComponent

bundle = NativeComponent.build(component, 'source.json',
                               work='/var/tmp/component-build',
                               out='/workspaces/versions/example_v1')
with bundle.load(component, module='original_provider',
                 pin='/sys/fs/bpf/example_v1') as version:
    with version.bind(scope='object') as link:
        print(link.info())
    version.unpin('/sys/fs/bpf/example_v1')
bundle.uninstall(wait=10)
```

Existing objects can retain the code after unpinning and owner close. Adding a
cgroup path to `bind(scope='object', cgroup=...)` creates a verified rule for
the cold creation interfaces, rather than a separate cgroup attachment.

```sh
python3 tools/rt.py components load --catalog catalog.json.gz --component operations:example_ops --native-source source.json --work /var/tmp/component-build --out /workspaces/versions/example_v1 --module original_provider --pin /sys/fs/bpf/example_v1
```

Use `--prepare-only` to build outside the target kernel, omitting `--pin`.
On the target, use the same command with
`--native-bundle /workspaces/versions/example_v1` instead of `--native-source`,
`--work` and `--out`. Loading calls standard `finit_module`, then loads every
descriptor and table. It does not select the version. A module-name collision
returns the kernel's `EEXIST` without removing the resident module. A failed
load or pin removes only the module installed by that call, after closing its
program and map owners.

`unload --native-bundle ... --version-pin ...` unpins the version, closes its
owner and waits up to ten seconds for standard non-forcing `delete_module`.
A retained object can keep the module busy; the command reports that errno
after unpinning. Retry the same command after the object closes to finish
retirement. No module is forcibly removed. These are cold operations; ordinary
calls carry no new checks or counters. The [source build/install controls and
CSVs](../../archive/experiments/rt-linking/component-source-20261028/analysis.md) cover
distinct native test results, native creator-cgroup/object selection, atomic
update, retained sockets, cleanup on failure and module retirement.

## Operations tables and object binding

A component object carries a `BPF_MAP_TYPE_OPERATIONS` marker named after each
native operations-table variable. Discovery supplies the methods and member
indices. `load(module=...)` resolves the actual structure, field offsets and
size from native BTF, imports a typed map into the same libbpf object, and fills
its selected slots with member program fds. Other slots preserve the native
table. A marker does not declare its own Linux layout. Nested table paths are
not supported by this client yet. Historical entry-only objects remain usable.

Use `version.bind(scope='object')` for the global object-creation selection,
or add `cgroup='/sys/fs/cgroup/example'` for a verified creator-cgroup rule. A file or inode
keeps its selected operations table across update, detach, process movement,
program unpin and version-owner close. Future objects use the updated selection.
`tables()` and global `link.info()['operations_ids']` expose the real map IDs; table
pins share the version directory with program pins. Update supplies every new
and expected table fd in one BPF_LINK_UPDATE transaction.

```sh
python3 tools/rt.py components load --catalog catalog.json.gz --component operations:example_ops --object version.o --module example_provider --pin /sys/fs/bpf/example_v1
python3 tools/rt.py components bind --catalog catalog.json.gz --component operations:example_ops --version-pin /sys/fs/bpf/example_v1 --scope object --pin /sys/fs/bpf/example_link
```

Add `--cgroup /sys/fs/cgroup/example` to create a verified rule selecting tables
for that cgroup. Rule syscall graphs require actual syscall roots. General
object invalidation requires the owner cache contract in [kernel_rule.md](kernel_rule.md);
the older cold creation hooks do not add quiescence to arbitrary owners. The
image used for the file/inode/socket controls refuses a global transaction
mixing patched text entries and operations maps; object scope publishes tables
without patching text. The newer [kernel mixed-publication step](../../experiments/v-linking/mixed-entry-20261028/analysis.md)
supports their joint transaction separately.
Source contracts, shared types, owned layouts and complete inline/entry
coverage remain required before a Linux component can be called replaceable.

The [inode controls and CSVs](../../archive/experiments/rt-linking/component-inode-20261028/analysis.md)
use ordinary VFS fstat/fchmod and reopen existing inodes through new file
descriptors. Inode creation reserves selection until its actual operations
table is known. The owner then retains only the matching map, releasing the
temporary selection sets. Unrelated inodes therefore do not keep component
modules alive. Existing selected inodes keep their map until destruction.

The [socket controls and CSVs](../../archive/experiments/rt-linking/component-socket-20261028/analysis.md)
load a proto_ops version containing verified scalar getsockopt/shutdown members
and a staged native release member. The native member frees the actual socket
state; it is required alongside the verified members in the same object and
operations map. Original native cleanup code must already be installed before
its descriptor is loaded. The command reports one staged member for each such
version. These controls cover a custom protocol fixture; complete Linux protocol
source/type checks and accept/socketpair inheritance are still pending.

Owned-layout epochs use the same component objects, program pins and entry link.
`ComponentEpoch(plan, versions)` accepts a prepared source-user plan and a mapping
from every required component ID to its loaded `ComponentVersion`. `link(module=...)`
creates one journal over their distinct BPF objects; `update(link, expected=...,
migration=fd, reverse=fd)` publishes their entries together. Component ordering
may change between versions. The C functions `rt_component_versions_link_epoch`
and `rt_component_versions_update_epoch` supply the same operation. They expand
native aliases, reject duplicate targets and order each update by the actual
journal's BTF targets. An equal target count with a different target set refuses
before migration. Objects retain their separate packaging and program fds.

`migrate build-layout-users` builds the Clang source reader. The plugin
`ebpfos-layout-users` takes an output path followed by selected record names;
run it with each configured C translation unit's flags. `runtime.link.layout_users.discover`
orchestrates that invocation. The reader includes interfaces, pointer casts,
containing records, `sizeof` and `offsetof`, even when LLVM later folds them.
`components plan-epoch --catalog CATALOG --inventory INVENTORY --source-users USERS
--type TYPE --out PLAN` joins those source identities to final native link units
and containing components, including inline copies. Repeat `--source-users` and
`--type` as needed. A shared private layout user selects every component that
holds it; it never needs its own patch site. The planner retains source and
inline-range accounting for that member, checks every selected entry's complete
source unit, and includes any further holders reached by that accounting. Only
the lack of an entry site for an explicitly private copy is discharged by its
holders. A native-only holder, unresolved range or unsupported component entry
still refuses the publication. The objects publish in one existing L1 epoch
transaction; no selection or ordinary call path changes.
Missing users, unaccounted source assembly and layout-dependent
data outside functions refuse preparation; operations-table layout epochs remain
unsupported. Documents must cover the configured sources of the current image.
This prepares their user publication, not a proof that an omitted translation
unit has no users. Ownership, populations, effects and layout compatibility still
require their existing preparation contracts; full-image integration remains open.


`version.link(module=..., epoch=True)` creates a `BPF_F_ENTRY_EPOCH` link;
`link.update(version, expected=..., migration=fd, reverse=fd)` passes both
callback program fds through libbpf's entry update options. `program_fd(member)`
selects an entry program. Migration callbacks must be entry points of a
separate callback component/version; the API accepts their program fds.
The CLI selects that catalog entry with `--migration-component NAME` and its
loaded version with `--migration-version-pin`. The component selector requires
the version pin; omitting the selector retains the main component's names.
Old bundles with non-entry callback programs need repackaging. Native callback descriptors remain unverified staged
programs, with their real source function's BTF checked by the kernel.

Epoch callback fds may also name verified or trusted `component/<member>`
programs. The journal resolves the callable export by the source module's BTF
`int(unsigned int)` declaration and retains the complete program graph. It
never calls the tracing context entry as a native callback. The same native
execution-context check used for entry replacement applies before publication.
Callbacks run only inside the stopped update, including UNDO after failure;
ordinary member calls are unchanged.
`ComponentVersion.build_migration` links generated conversion IR into a supplied
BPF population callback before ordinary object packaging. Its temporary storage
is separate from the retained objects and is used only during the epoch. The
component loader leaves internal maps unmapped in userspace so the verifier
can grant exclusive program ownership. Load logs keep statistics and errors;
verbose instruction traces must not make a valid load fail for lack of space. Population closure, ownership and the
migration's state-preservation contract remain preparation obligations.
`build_population_migration` supplies the common live-count callback from the
BTF generator's record sizes and a source capacity. The source adapters follow
`epoch_population.h`; each APPLY must enumerate the current objects again.
Snapshot addresses support only failure rollback within that stopped transaction.
Objects created after publication and objects reusing freed addresses enter the
next snapshot. This handles supplied bounded populations, while allocator and
complete type-user discovery remain separate preparation work.

`rt_epoch_snapshot` separates the current `record_bytes`, converted `target_bytes`
and allocator `storage_bytes`. Zero optional sizes retain the equal-size mode.
The adapter must supply the actual private storage extent and a backup of
`capacity * storage_bytes`; growing a record never grows that allocation.
Preparation refuses either layout beyond its storage, malformed frame sizes,
overflowing capacities or preserved ranges outside either layout. Source and
converted frames pack their respective record sizes. Commit leaves every
object at its original address, copies converted fields and zeros unused
storage after a smaller target. Failure restores the full original managed
extent, including the tail; preserved live bytes are excluded throughout.
Partial-commit adapters use `rt_epoch_snapshot_write` for the same behavior.
BTF-generated conversion also accepts an explicit reversible enum-value policy
(`version_pass.cpp --field-enum FIELD=OLD_NAME:NEW_NAME,...`). Enum/enum64
widths and signedness come from BTF. Every declared value needs a pair;
aliases must induce a bijection on numeric values. Both directions reject
unknown current values before destination stores, and reverse maps current
state. The same population builder, Native snapshot adapters and atomic
entry-link update carry these conversions; no ordinary source call changes.
The policy's semantic meaning and population coverage remain contracts.
`rt_epoch_snapshot_add` refuses duplicate or overlapping allocation spans before
copying the proposed payload. It checks the full `storage_bytes`, including
spare capacity that commit clears or rollback restores. Adjacent spans remain
valid. NULL and wrapping spans refuse preparation as well.
For grouped populations, use `rt_epoch_snapshot_add_disjoint(snapshot, frame,
payload, previous, previous_count)` with every earlier population's snapshot.
Those snapshots must have been finished earlier in this same stopped
transaction. The helper checks their allocation spans before touching the
proposed object; an overlap returns `-EEXIST`, so the link update aborts before
any population commits. Begin discards previous enumeration addresses, allowing
freed addresses to be reused in later epochs. These checks run only in Native
epoch preparation. They do not discover other aliases, prove live allocation
extents, or establish ownership, population coverage and temporary-storage
separation; those remain source-adapter contracts.
For adapters with a `collect` helper, `build_population_epoch` first calls
every collector, then every prepare/conversion, then every commit. All supplied
populations must use collection together. `epoch_capture.h` provides that
protocol: `rt_epoch_snapshot_enumerate`, `enumerate_add`, and `enumerate_finish`
record addresses without copying object values or writing source/backup data
buffers. `rt_epoch_snapshot_capture_all` then validates every supplied source
frame and backup against all supplied live storage spans, the other data
buffers, descriptors, address arrays, preserved-range metadata and the
snapshot-set array, before its first clear or copy. An overlap returns
`-EEXIST` without changing the live objects or undo values. This includes a
backup that aliases an object in a later population.

Prepare calls `rt_epoch_snapshot_prepare_captured` only after successful group
capture. Capture and rollback readiness are separate: an unvisited prepare
must not restore another population's saved values. A second prepare in the
same transaction reuses the captured data rather than overwriting undo values.
Begin enumeration again for each update or reverse update. The source buffers
must stay live throughout that stopped transaction; their saved addresses grant
no reference beyond it. Native descriptors and enumeration address arrays are
private control storage supplied by the adapter. Complete populations, actual
allocation extents, valid memory, distinct virtual aliases, converted-output
separation and object lifetime remain contracts. The mode changes only epoch
preparation and adds nothing to ordinary calls. Existing eager adapters keep
their explicit workspace-separation contract.

This supports layouts fitting declared spare capacity; allocator discovery,
allocation replacement and rebasing aliases remain separate work.

When a generated layout declares `preserved_in_place`, its source adapters
must exclude those ranges from snapshots, commits and rollback. The BTF emitter's
`GM_PRESERVED_RANGES` and `GM_PRESERVED_COUNT` initialize the optional
`preserved`/`preserved_count` fields in `rt_epoch_snapshot`. These fields can
contain live locks, list links, references and pointers with unchanged BTF
layout and meaning. Their bytes never enter temporary storage and never move;
only the other integer fields are converted. This neither rebases aliases
into moved fields nor establishes full owned-type users.

`version-pass --field-paths` converts nested records and fixed arrays through
their full-width integer leaves. Policies name paths such as `data.cells[1].a`;
`[*]` selects each element of a fixed array for widening, removal, preservation
or defaults. Renames use exact paths. A preserved path may name an unchanged
aggregate or pointer field; its offset, extent and complete BTF type must stay
the same in both layouts. The generated range list keeps those bytes outside
snapshot, conversion and commit. Other leaves must be plain integers. Unions,
flexible arrays, qualified managed storage and moved preserved state refuse.
All reverse narrowing checks run before any target store, including failures in
the last array element. This handles a declared population's representation;
it does not discover ownership, rebase references or prove source invariants.
Migration codegen keeps the population's element index with upstream LLVM's
`-disable-lsr`: a byte-counter equality loop lost the verifier's bound at an
80-byte stride. Ordinary component versions keep their existing codegen.

This first kernel mode is global and module-local, supports reserved entries and
the supported direct callers of `noinstr` entries, and excludes operations
maps and cgroup layouts.

`build_population_epoch` combines supplied populations in one entry callback.
Pass a list of dictionaries with `conversion_ir`, `layout`, `max_objects` and
`helpers`; each helper set follows the same prepare/commit/restore protocol.
All conversions finish before the first commit. A failed commit restores every
visited population in reverse order; an early failure never restores another
population's stale snapshot. Disjoint populations, source capacities and the
complete users of their owned types remain caller obligations. This composes
existing stopped migration work and adds nothing to ordinary calls.

`Components.with_owned_types(original_ir, native_btf, work=...)` reuses the
production allocation/closed-writer analysis on the complete original bodies.
It attaches positive type owners and native BTF layout versions to their final
components. Allocators or writers may share ownership inside one component.
A private source owner also supplies its fact to every holder, when all observed
owners have the same holder set. Different or partially overlapping owner sets,
or an unmapped owner, stay unresolved. The existing per-function analysis keeps
its default behavior.
These facts provide neither pointer trust nor a complete ownership inventory.
`components discover --type-btf` exposes this preparation.

`owned_publication` (or `components plan-epoch --owned`) combines those owners
with the existing source-user and inline-unit closure. Every changed type
needs one original-source ownership record, and every holder's entries join the
transaction. Shared copies retain the same source owners and native layout;
the plan records their `components` together instead of choosing one arbitrary
owner. A missing holder fact or conflicting native layout refuses preparation.
Pass `population_users={type_name: [source_function, ...]}` (CLI
`--population-users FILE.json`) for allocation, free or other lifetime functions
whose interfaces erase the changed type. Their complete native units and
containing component entries join the same publication, including inline copies.
A missing source function, unpatchable unit or unsupported containing component
refuses the whole plan before publication. These are supplied population
contracts; the planner does not discover arbitrary opaque lifetime paths.
`ComponentVersion.build_owned_epoch` accepts that plan and declared disjoint
live populations, each naming its type, forward/reverse IR, BTF migration
layout, source capacity and adapter helpers. Its old layout version and size
must match the selected owner's native BTF; every changed type needs a supplied
population. It builds forward/reverse stopped callbacks through the existing
grouped migration builder. Native versions remain staged; this preparation
still relies on the caller's complete original sources, complete live
population, lifetime/quiescence, conversion meaning and co-running-version
contracts. It does not infer arbitrary untyped aliases or perform the earlier
CO-RE/side-field policy selection.


For the command, add `--epoch` to `components link` (or global `bind`). Update
accepts `--migration-member` and `--reverse-member`; the members normally come
from the new pinned version. An explicit reversal must reuse the retained
program objects, rather than load another pair naming the same native
functions. `--migration-version-pin` selects that retained callback version;
use its component name when it is separate from the ordinary code component:

```sh
python3 tools/rt.py components link --catalog catalog.json.gz --component NAME --version-pin /sys/fs/bpf/first --module MODULE --epoch --pin /sys/fs/bpf/link
python3 tools/rt.py components update --catalog catalog.json.gz --component NAME --version-pin /sys/fs/bpf/second --expected-version-pin /sys/fs/bpf/first --link-pin /sys/fs/bpf/link --migration-member forward --reverse-member reverse
python3 tools/rt.py components update --catalog catalog.json.gz --component NAME --version-pin /sys/fs/bpf/first --expected-version-pin /sys/fs/bpf/second --link-pin /sys/fs/bpf/link --migration-component CALLBACKS --migration-version-pin /sys/fs/bpf/callbacks --migration-member reverse --reverse-member forward
```

Link listings expose `epoch_flags`, `migration_prog_id` and `reverse_prog_id`.
Ordinary updates keep an outstanding inverse. Detach and final close use the
kernel's existing inverse/retirement protocol. Older component libraries keep
their ordinary operations and omit epoch listing fields; requesting epoch
operations with one returns `EOPNOTSUPP` without falling back to an ordinary
link or update. The existing C entry helpers use the same BPF commands; no
journal ioctl or separate control interface is introduced.

## First-use side fields for Native owners

`runtime/link/object_side.h` supplies the Native allocation/free part of dynamic
added-field storage. `rt_side_first(object, layout, flags, context, &data)` uses
the kernel's existing livepatch shadow table, keyed by the original object and
`layout.id`. The owner reserves that group ID for this adapter throughout the
object lifetime; unrelated raw shadow users must use another ID. A successful first use zeroes the payload and runs its optional
constructor. Compatible later versions reuse current values, without rerunning
initializers. `layout.version` names the prepared side-layout generation, whose
BTF hashes remain in the link plan. A size or generation mismatch refuses with
`ESTALE`, leaving the existing payload and output pointer unchanged; it cannot
silently resize live state. Changed meaning/representation needs the owned
epoch. Constructor failure publishes no shadow entry and leaves the caller's
cached pointer unchanged. A failed constructor cleans up its own partial
resources and restores any original/external state it touched; callbacks return
zero or a negative Linux error. Payload alignment is at most that of `unsigned long long`.

`rt_side_first_many(object, requests, count, flags, out)` prepares several
field groups before returning any data pointers. Failure removes only groups
created by this attempt, in reverse order, retaining preexisting current state
and every output element. Repeated IDs can share one group. Constructors keep
the descriptors and existing groups unchanged and undo their own external
failure effects. Temporary preparation memory is released on either outcome.
The owner may publish/cache the resulting pointers only after full success.

The source owner calls this helper only at first access or update, under its
existing exclusion after all old operations/aliases have drained. It caches
the returned pointer for ordinary methods, which do no table lookup or added
check. Original fields and protocol state stay in the original allocation.
`rt_side_forget(object, id)` calls the stored destructor and removes that group
before the original object's storage may be reused. Compatible code updates
retain the original destructor; its module must stay alive until every such
object has been freed. Constructors/destructors run under the livepatch shadow
spinlock and must not sleep. `CONFIG_LIVEPATCH` is required. No new registry,
selection rule, ordinary accessor or execution engine is introduced.

The KVM diagnostic has dynamically allocated original objects with native locks,
references and aliases, explicit cached side pointers, compatible source methods,
a held kernel frame, failed construction and pool-slot address reuse. The owner,
methods, helper and lifetime hooks all remain Native. This is an owner API,
not automatic compiler lowering, complete Linux free-hook discovery or a new
verified-pointer/lifetime admission. The ordered compiler policy still handles
static side fields only; dynamic field lowering and owner adoption remain L5
work. Selection and binding code are unchanged.

## Cached object-field compiler

`ComponentVersion.prepare_object_fields(original_ir, new_ir, owner=...,
data_field=..., state=..., initializer=..., defaults=..., work=..., tool=...)`
invokes `migrate/object_fields.cpp`. The source owner has an unchanged named
record and an existing `void *` data slot. For an offset-only change the slot
keeps its original pointer: Native uses the live field offsets and BPF uses
standard CO-RE. No side view, constructor or first-use hook is generated.
The report has `side_bytes: 0`, empty `storage` and `initializer: null`; the
supplied initializer name is unused and defaults must be empty. Added fields
instead need the Native quiet boundary to create side storage and replace
that data pointer with the returned cached view.
The compiler lowers methods loading that slot: retained scalar accesses and
pointer loads address the original allocation through the view's original
pointer; added integer fields address the view directly. Untouched pointer and
aggregate members retain their source types and storage. Volatile and atomic
operations retain their ordering; an insufficient atomic alignment refuses.
Old logical TBAA and alias-scope metadata is removed from rewritten memory
operations, because their physical bases and offsets have changed.

The pass also emits an `int(void *, void *, void *)` initialization helper.
A normally compiled Native constructor calls it directly and supplies the
usual callback instrumentation and module lifetime. Explicit unsigned default
bit patterns initialize every added integer field. The report gives the
payload size, alignment and field offsets; the owner supplies that capacity
to `rt_side_first`. Native code generation keeps the input module's ABI and
code-model flags and the methods' target attributes. Ordinary methods receive
no table lookup, accessor call or new check. The owner may return its data slot
to the retained original pointer only at another complete quiet boundary.

Preparation requires matching source layouts and unchanged owner interfaces.
The local pointer's complete source type selects a record; equal LLVM shapes
do not select another source type using that owner slot. Old logical pointer
size/alignment promises on the slot load are also discarded for the new view.
Escaping payload pointers, direct state arguments/results, state globals,
other allocations/locals in the supplied IR, changed retained representations
and unsupported accesses refuse this path. Compiler-added NULL debug locations
are not live state accesses and add no pointer fact. Complete configured source
users, opaque aliases, original/side lifetime and exclusion remain Native owner
contracts; this does not discover arbitrary Linux ownership or free hooks.
The resulting IR still needs its actual program-tier checks. Native ordinary
versions use the existing privileged program type and L1 link. This API neither
changes L6 selection nor establishes new eBPF verifier admission. General
automatic dynamic policy selection and complete owner adoption remain L5 work.

The same preparation is available inside `prepare_layout_update`. A version's
`object_fields` map names each changed source type and supplies `owner`,
`data_field`, `initializer` and `defaults`. The source layout classifier first
establishes that every selected change is offset-only or adds integer fields
with retained representations. Offset-only owner slots retain their original
allocation. When fields are added, the cached-view pass relocates retained
offsets and splits additions together.
Added volatile integers qualify because both side-field passes preserve their
access ordering. Retained qualifier or representation changes keep the epoch
path, as do explicit `meaning_changes`, even if an owner descriptor is present.

Cached-view descriptors select the changed records reached through owner slots.
Other changed records in the same supplied source scope then use the static
CO-RE and side-field passes. Native static records and record arguments use the live source field offsets
directly, including scopes that also prepare cached/static additions. Their
argument descriptions are rebased to the original layout. Native code needs no
CO-RE intrinsic or accessor; BPF still emits standard CO-RE and lowers existing
preserve-access intrinsics through the upstream pipeline. The same field pass
also discovers offset-only opaque owner slots from argument source types and
complete local pointer descriptions. The matching original function must load
the same named state through the same owner argument and slot; the owner layout
stays unchanged. Several slots can refer to the same original allocation.
Slot discovery uses complete source member descriptions, including a first
member whose address needs no LLVM struct GEP. No descriptor, side allocation
or constructor is needed for this case. Retained representation changes and
unknown escapes still need the separately specified layout policy; discovery
does not infer initialization, ownership or population lifetime. After argument
and global rebasing, remaining typed payload locals, record GEPs and result
interfaces must correspond to a completed rewrite or use the migration policy.
One rewritten access cannot authorize a different access at the candidate offset;
a direct cast without a local pointer description therefore needs that policy.
Rewritten accesses
discard logical-layout alias metadata while retaining atomic/volatile ordering
and the original storage binding. Defined typed helper calls can forward a
whole record within the supplied old/new source scope; their arguments are
rebased in the same pass. Every use of that record in a call is considered
together, so a whole-record argument does not authorize another interior
pointer. Original writer facts follow those source calls. Source call bindings
are collected before any callee debug signature is rebased, preserving caller
interpretation independently of function order. A structured unsupported view or
static use falls back to the owned epoch; a compiler failure remains a compiler
failure. No partial mixture is published: a static refusal discards its earlier
cached view, and any selected epoch discards every view and initializer.
Tentative object views are discarded when migration is selected. Successful
receipts return the generated helper and physical field reports with each
version's IR. Supplied frozen tool directories remain inputs: a missing object
compiler is built in the work directory. This still relies on the declared
owner/lifetime/source closure and does not discover arbitrary Linux slots.

## First-access object migration

`runtime/link/object_epoch.h` implements a Native owner's version tag for
one-object migration. `rt_epoch_object_init` records an allocation's actual
initial generation, and `rt_epoch_object_forget` invalidates it at release.
These generation IDs name the owner's prepared layouts/conversions; their BTF
hashes remain in the link plan. Different meaning generations may share a BTF
layout hash. Metadata stays outside the managed payload.

At first access, `rt_epoch_object_migrate(tag, from, to, action, context)` returns
immediately for the desired generation. Otherwise it requires the stated source
generation, invalidates the tag during `action(context, RT_EPOCH_APPLY)`, and
publishes the desired tag only after success. Failure calls the same action with
`RT_EPOCH_UNDO`; successful undo restores the source tag. Failed undo leaves zero,
so the owner must refuse ordinary methods until recovery or safe destruction.
Actions return zero or a negative Linux error. Reentrant/unknown generations
refuse without running another conversion.

Build the conversion through `build_population_migration(..., max_objects=1)`.
The Native prepare/commit/restore adapters address only the current object.
Native or verified callback programs can replace those adapter entry functions
through the ordinary L1 link; no new execution engine is involved. On the
verified arm, the field conversion runs as eBPF while the source owner and
population adapters remain Native. Before APPLY can fail, the action must discard
any previous object's undo readiness; otherwise an early failure can rewind a
different object's current state. The fixture exercises this failure before
prepare, partial commit, invalid enum values and a current-value inverse refusal.

The owner supplies its existing exclusion, a genuine boundary with no operation
or alias using the old layout, complete source users, live storage and matching
BTF conversion policies. It invokes this helper only at first access and uses
ordinary source methods directly afterwards; those methods read no version tag.
An old method held on a kernel thread prevents migration/free until it returns.
A new lifetime initializes its own tag, even when storage is reused. The helper
does not select a version, alter L6 binding, discover Linux owners, manufacture
quietness, or turn a one-object adapter into an eager complete-population epoch.
The KVM owner has a private pool with mixed layouts and a one-record workspace;
this is not automatic whole-image or arbitrary alias/lifetime admission.

## Ordered layout preparation

`ComponentVersion.prepare_layout_update(versions, work=..., tools=...,
epoch=..., migration_tool=...)` connects field preparation to owned migration.
Each version supplies its `component`, `original_ir`, `new_ir`, and a `types`
map from requested original record names to target record names. The LLVM
`layout-types` reader compares complete source descriptions. CO-RE and static
side-field transforms are tried in that order. Unsupported representations do
not become compatible merely because those passes have nothing to rewrite;
compiler failures without a structured unsupported-layout result stop preparation.

A source scope with no requested layout or meaning change keeps its original
candidate IR and runs neither field transform. This includes unchanged Native
components and opaque Native dependencies in a joint publication. An explicit
empty `types` map selects no layouts in that component; it cannot discharge a
meaning change missing from every supplied source scope. Source compatibility,
complete users and the selected program tier are still separate obligations.

The returned `versions[].ir` is compiler input, to be compiled in the selected
tier. On the field path, bind its native storage with `typed-kernel-globals`
and package it normally. If physical migration is required, `epoch` supplies
`plan`, `populations`, `forward` and `reverse` for `build_owned_epoch`. Every
publication component must have one version, and the original ownership plan
must cover the requested changed types. Each version then also supplies
`old_btf` and `new_btf`: the shared source/BTF matcher checks complete source
layouts and the migration report's source and destination layout hashes.
Names and sizes alone are insufficient. All tentative old-layout relocations
are discarded; the returned IR describes the requested physical layout.
For a changed field meaning, add its source type to `epoch.meaning_changes`.
The ordered preparation then requires the supplied owned population and
conversion even if the source type and BTF hash are unchanged. It retains the
structural classification as `layout_strategy` and selects `epoch`; neither
offset relocation nor side storage implements a meaning conversion. For
example, one unchanged enum can reinterpret its existing numeric values:
`--field-enum` declares their reversible correspondence. The old and new BTF
hashes remain equal; no semantic fact is inferred from them. Every named type
must be selected explicitly or present in automatic discovery through the
population's type correspondence. All its users must publish together.
Omitting `meaning_changes` retains structural preparation, so merely supplying
fallback epoch artifacts does not require an otherwise unnecessary conversion.

`callbacks` names the generated forward/reverse BPF objects. Compile the
ordinary versions and publish the full plan with these callbacks in one
`ComponentEpoch`, using the existing entry-link operations.

Omit a version's `types` map to discover changed named struct layouts from its
complete supplied old/new source modules and `old_btf`/`new_btf`. The compiler
indexes each module once. It compares the existing BTF layout hashes and checks
changed source descriptions against that BTF. A named pointer's pointee changes
are discovered separately; they do not by themselves change its holder's
storage hash. Migration reports in `epoch.populations` supply explicit old/new
type correspondences, including renamed records. Unmatched new or removed
named records refuse automatic mode, since their correspondence is unknown.
Use an explicit `types` map when the version also adds or removes independent
local record definitions. An unchanged set of distinct same-named C records
needs no migration; an ambiguous changed name refuses. A stronger source
alignment or member contract can be absent from BTF's size/offset hash;
preparation refuses that unsupported change, even in explicit mode, instead
of assuming the running allocation satisfies it. Nothing is inferred
from anonymous types, forward declarations or a missing source definition.
The input module must describe the source scope intended for this version;
discovery does not decide which source bodies to deploy or prove that the
supplied modules contain the whole image.

The method prepares artifacts; it does not load programs or publish versions.
The caller supplies all requested changed types or complete discovery inputs, configured source users,
disjoint populations, their lifetime and storage extents, and the conversion's
state-preservation contract. This is not automatic whole-image change discovery,
a general side-table lifetime implementation or an alias proof. The result and
earlier-stage refusals are retained in `layout-update.json`.

`ComponentVersion.build_layout` prepares global and record-argument field layouts
in the required order: standard CO-RE field relocation, added-field storage, then
native binding and component packaging. Its `original_ir` and `image` describe
the running objects. The optional `tools` directory comes from
`migrate build-layout-fields`; the default builds it in the supplied work
directory. Changed representations and escaping objects refuse preparation;
a migration still requires the existing epoch API and its ownership contract.
The surrounding record may retain pointer and aggregate members. Their source
and IR field types must match, including pointer qualifiers and nested layouts;
these two static passes lower complete integer accesses and retained pointer
loads. A pointer load keeps its type and volatility; it adds no pointer trust,
nonnull fact, lifetime or write authority.
An unused retained member stays in the native object, even when its source
offset changes around an added or relocated scalar. No pointer, aggregate,
lock, list or reference state is copied to side storage. Added non-integer
fields, pointer stores, aggregate accesses and integer views of pointer cells
still refuse this path. Clang's atomic pointer builtin can become an integer
load after optimization; that form remains a refusal.

CO-RE also relocates complete integer accesses and pointer loads through record arguments. The
function's native pointer interface keeps its original record layout, qualifiers
and argument annotations; the changed record survives in standard CO-RE access
metadata. Original NULL tests and atomic/volatile ordering remain. All fields,
including untouched pointer and aggregate fields, must retain their types.
Escaping pointers, added/removed argument fields, representation changes and
missing complete IR shapes refuse this preparation. Direct global arguments
can name vmlinux or module records: the verifier retains the BTF object with its
type ID and checks calls in that namespace. A module reference follows the
program through ordinary BPF retirement. This keeps the type provider alive;
it establishes no live object, pointer trust or write authority. Native by-value
record fields containing module-record pointers remain unsupported.

Added scalar fields of static objects can be lowered by
`migrate/side_fields.cpp` before the ordinary native storage binder and component
packager. `load(previous=old)` shares only `.data.side.*` maps with compatible
integer BTF; a pinned previous version also supplies its maps through the
programs' map IDs and their full DATASEC names. Map BTF remains the original
map's BTF after several generations. New fields keep their initializer.
Same-layout entry-link updates refuse a fresh map for an existing side field;
this includes generated operations-table methods, using their native BTF field
indices. Creation and update also compare independent active journals under the
entry lock, including cgroup and operations-only bindings. The native attachment
BTF scope distinguishes module symbols with the same spelling. A binding cannot
introduce another map for the same scoped side field while another journal uses
it; an epoch confined to one journal cannot replace another binding's state. A validated migration epoch may replace the representation. These are
cold publication checks. Retained fields stay in the
native allocation. The loader checks the module binding at load time and
carries the compiler's original write tags to each final function before
verification. Attachment BTF supplies module field IDs; ordinary vmlinux
write records keep their existing scope. The static case adds no lookup or
check to a call. Dynamic Native owner hooks are described above; automatic
field lowering and complete allocation/free integration remain unfinished.

These options expose the protocol and do not establish ownership, complete
live populations, source equivalence or layout-policy admission. Source/type
integration must still choose current-layout relocation or added-field side
tables before an epoch when those suffice. The native scalar fixture and its
verified callback variant do not establish Linux component admission. The
BPF conversion variant verifies the generated scalar conversion body; its
population snapshot and publication helpers remain native, and its supplied
closed population is not general owned-type user discovery.

`components discover-users` reads every member of a configured thin image
archive and runs the source layout-user compiler with each saved `.cmd` recipe.
Generated headers stay relative to the build; `--source-tree` relocates retained
source headers while preserving the image's debug prefix maps. Pass its output
to `components plan-epoch --source-users`. Every source unit must parse before
that intake can prepare a publication; missing recipes, missing sources and
assembly members refuse instead of silently reducing the user set. The plan
includes inline holders and every entry of each containing component, including
users of layout constants folded before LLVM IR. It supplies users for the
provided archive, not a proof of ownership, complete live populations, source
equivalence or compatibility with other images.

```sh
python3 tools/rt.py components discover-users --build BUILD --archive BUILD/vmlinux.a --source-tree SOURCE --plugin layout-users.so --type TYPE --work WORK --out users.json.gz
python3 tools/rt.py components plan-epoch --catalog catalog.json.gz --inventory inventory.json.gz --source-users users.json.gz --type TYPE --out epoch.json
```

Unpadded module entry points can also use the entry link when the source
contract closes their direct callers within that module. The linker decodes
and switches the existing CALL and tail-JMP instructions under stop_machine;
it adds no entry padding or per-call dispatch. Ordinary task-context entries
accept the existing Native and verified eBPF forms. For `noinstr` entries,
replacements still have to be Native module functions in `noinstr` text.
Exported targets, unsupported branches and mixtures with ftrace-direct sets
refuse. Indirect, external-module,
mutable, NMI/MCE and transaction users are outside this first caller form;
the decoder does not prove their absence or automatic component completeness.
[Coverage and execution CSVs](../../experiments/v-linking/notrace-20261028/analysis.md)
record the fixture gain and unchanged Linux-component admission scope.

Global operations-table links can coexist when they target disjoint original
BTF table variables. Creating, updating, detaching or closing one link keeps
the other bindings. The kernel prepares an immutable combined selection and
publishes it with any direct entry changes; existing objects retain the
methods selected at creation. Two global owners of the same original table
still refuse with EBUSY. The historical L3 cgroup composition is superseded
by verified rule links. Disjoint rule targets compose. Overlapping alternatives
in scopes that can both match belong in one rule's prepared catalog; disjoint
cgroup subtrees may select those bindings through independent enforced rules.
There is no separate child-cgroup publisher.
Disjoint table bindings do not establish source or shared-data compatibility.
[Composition, migration and execution CSVs](../../experiments/v-linking/composition-20261028/analysis.md)
record the supported scope.

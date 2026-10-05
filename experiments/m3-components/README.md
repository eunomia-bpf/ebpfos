# Whole-IR component discovery

`manifest.json.gz` is generated from the pinned canonical Clang 18.1.3
linked IR and matching image BTF in `/workspaces/canonical/20261004-f696333e3/`.
It contains BTF struct layout versions, exact per-field readers and writers,
binding-evidenced ops tables, member functions, typed exports and imports,
read/write type-version sets, and all 1,031 BusyBox function assignments.
`REPORT.md` and the TSV views are generated from that manifest.
`field-accesses.tsv` shows each BTF-named field's reader functions, writer
functions and writer source files. `bulk-accesses.tsv` records constant-size
LLVM memcpy/memmove/memset ranges and their exact struct member overlaps.
Sources read, destinations write; partial field overlaps count. Member spans
come from the canonical native LLVM DataLayout and map to matching-image BTF.
The pass requires identical pointer bases and constant offsets, excludes
padding and overflowing ranges, and keeps whole-object addresses distinct
from field zero. Opaque objects without struct GEPs and unknown lengths do
not establish ownership through this rule. `offset-accesses.tsv` keeps exact E2
`@bit` offsets that have no BTF field name; they remain type-level writer
evidence but are not called named fields in the report. Offsets beyond every
matching BTF object size are retained in `out-of-bounds-offsets.tsv` and do
not establish object ownership.
An exact offset matching one named, non-bitfield BTF member or a fixed-array
element boundary becomes a field access, including a member nested under
anonymous structs or unions;
`resolved-offsets.tsv` records that evidence. Offsets with competing BTF
members and anonymous members with no unique named target stay unresolved.

Reproduce with LLVM 18 and libbpf. Keep full analysis facts and JSON in the
reusable build directory; raw result logs stay in `results/`.

```sh
work=.build/m3-cpp-port
inputs=.build/m3-discovery-inputs
run=results/m3-cpp-port-20261005
canon=/workspaces/canonical/20261004-f696333e3
mkdir -p "$work" "$inputs/ownership" "$inputs/ops-callback" "$run"
sh tools/ownership/build-ir-pass.sh "$work/ownership.so"
sh tools/componentizer/plan/build.sh "$work/inventory.so"
sh tools/componentizer/discovery/build.sh "$work/discover"
sh tools/ownership/build-btf-tools.sh "$work"
E2_WHOLE_IR=1 E2_OWNERSHIP_DIR="$PWD/$inputs/ownership" \
  opt -load-pass-plugin="$work/ownership.so" -passes='default<O0>' \
  -disable-output "$canon/linked-ir.bc"
P_PLAN_DIR="$PWD/$inputs/ops-callback" \
  opt -load-pass-plugin="$work/inventory.so" -passes='default<O0>' \
  -disable-output "$canon/linked-ir.bc"
"$work/discover" --ownership "$inputs/ownership" --ops "$inputs/ops-callback" \
  --btf "$canon/vmlinux.btf" --elf "$canon/vmlinux" \
  --busybox experiments/m2-busybox-set/canonical-executed.tsv \
  --out "$work/manifest.json" > "$run/discovery-summary.json"
gzip -n -c "$work/manifest.json" > experiments/m3-components/manifest.json.gz
python3 tools/componentizer/discovery/report.py \
  experiments/m3-components/manifest.json.gz experiments/m3-components
"$work/field-ownership" --manifest experiments/m3-components/manifest.json.gz \
  --btf "$canon/vmlinux.btf" --elf "$canon/vmlinux" \
  --out experiments/m3-components/field-ownership.tsv \
  --summary "$run/field-summary.json"
python3 tools/componentizer/discovery/field_report.py \
  --summary "$run/field-summary.json" \
  --manifest experiments/m3-components/manifest.json.gz \
  --btf "$canon/vmlinux.btf" --elf "$canon/vmlinux" \
  --out experiments/m3-components/FIELD-OWNERSHIP.md
python3 tools/componentizer/discovery/test_discover.py \
  "$work/discover" "$work/ownership.so" "$work/inventory.so" "$work/field-ownership"
```

`discover.cpp` joins structured E2/P LLVM-pass facts. `btf_model.cpp` traverses
libbpf BTF types directly and computes versions; `field_ownership.cpp` publishes
candidate ownership without selecting ambiguous fields. Neither tool parses
source or IR text. Python renders reports and runs tests only. `CPP-PORT.md`
records the complete canonical comparison and the C++ migration KVM trial.

The analyzer admits exact E2 field accesses and P direct ops-table stores into
uniquely typed BTF fields as writer evidence. A GEP's dynamic struct-array
index does not change its constant member offset; the inventory records that
member offset for BTF matching. It keeps
unversioned LLVM type names and tables with tied or absent writer overlap out
of assigned components. A single writer source is a discovery candidate, not
proof of exclusive ownership; aliases, pointer escapes, synchronization and
lifetime remain separate obligations. No KVM execution is implied by this
static inventory.
Named BTF typedefs over anonymous structs provide their struct layouts as
versioned object types; numeric LLVM anonymous names without a BTF match remain
unassigned. The migration generator accepts these typedef names as layout inputs.

Cross-component imports match an exported symbol and its BTF function type.
Each callable BTF signature also records the versions of named object types
referenced by its parameters and return type; these interface versions are
separate from the member functions' observed read/write access sets.
The generated `unresolved-imports.tsv` keeps candidate edges without a BTF
type separate; `cross-imports.tsv` includes the matched prototype. Parameter
names are omitted from function types because they do not change the call ABI.
Callback-slot and registration-argument matching also resolves C typedefs to
their underlying types. Qualifiers, integer encodings and distinct object
types still differ; named typedefs over anonymous structs retain their object
identity. The manifest keeps both the original and canonical callable types.
Canonical matching does not change the layout fields or hashes used for
version binding and migration.
Direct callback arguments to registration calls are inventoried separately.
`callback-registrations.tsv` matches the callback's BTF function type to the
registration API's BTF parameter at the observed argument position and reports
candidate components on both sides. Registration alone does not assign an
object owner; absent or mismatched BTF types remain explicit.
Enum names, values and encoding are included in field type versions.
Integer bit offsets and widths are included alongside size and encoding.
An inline child struct contributes its layout to the containing type version.
Pointers to named structs or typedef-backed anonymous structs keep the pointee
as a separate versioned type;
exact dereferences recorded by E2 appear in the component's read/write sets.
Ops tables enter a component only when the IR shows a direct table-pointer
store or a global initializer binding. Call-argument references remain
separate evidence. The `table-evidence.tsv` view names each binding site and
the table's BTF type version when callback slots or binding fields identify one; these links
are still discovery candidates. IR table type names can be provisional after
whole-program type folding, so the generator resolves a BTF table layout when
its indexed callback fields match all available BTF function types. A BTF-typed
binding field can disambiguate matching layouts when every observed store or
initializer site names the same table type and its indexed slots are function
pointers; missing or conflicting sites leave the type unresolved.
Callbacks present only as IR declarations are component imports, even when
they occupy a bound table slot. They are not source members or local exports;
`external-slots.tsv` records their table references. A definition in one input
unit takes precedence over declarations from other units.
When BTF represents a callback slot as `void *`, the IR's nominal table type
can identify the layout only if every occupied slot is a BTF pointer and at
least one other slot has an exact BTF callback signature. Typed binding fields
are resolved by their byte offset because LLVM and BTF field indices can differ.
Unresolved tables retain no claimed BTF type version.
LLVM's `llvm.used` and `llvm.compiler.used` globals only retain definitions;
their references are reported separately, and typed initializer sites beneath
them cannot establish a runtime registration. `unassigned-ops.tsv` records
tables left without an owner.
When every direct store of a table names the same struct field and that
field's BTF pointer type matches the table, the table belongs to that struct's
candidate. The direct IR store is also exact writer evidence for that field.
The field match uses the unique BTF byte offset and pointer type: LLVM and
BTF field indices can differ for the same object layout.
The inventory recovers a constant byte offset from a byte GEP rooted in a
typed struct-array element only when it lands on an exact LLVM member boundary.
The same field/type match applies to table pointers in named struct global
initializers. Other bound tables use writer overlap;
`registration-stores.tsv` and `initializer-stores.tsv` show resolved BTF
fields. Tables placed into multiple typed object fields remain unassigned
because those stores do not name one owner.
Writer overlap also cannot assign a table to a different object than an
observed typed field target; such conflicts stay in `unassigned-ops.tsv`.
An exact BTF-typed global initializer can establish a table-only component
when E2 finds no runtime field writer for its descriptor type. Such candidates
are labeled `table_only_candidate`; their functions come from the bound table
slots, and they are not counted as single-source writer ownership.
A self-typed descriptor table also belongs to its own object type when every
occupied callback slot matches the BTF layout, a non-retention global
initializer binds it, and no typed parent field points to another owner.
It can join an existing writer candidate or create a table-only candidate;
the binding is discovery evidence, not proof of runtime registration.
An opaque direct store can name an owner when the matching BTF table type
appears in exactly one candidate object's field, every observed direct
registrar writes that object type, and every typed callback takes that object
as its first argument. Conflicting typed stores still prevent this inference.

## BTF versioned live-state trials

Run `sh experiments/m3-components/run-version-kvm.sh`. It reuses G's existing
eventfd route-gate fixture, generating `eventfd_ctx_v2` by adding one field
to the fixture image's BTF. `version_pass.cpp` emits the field migration as
LLVM IR and version hashes from the old and new arena BTF layouts; `llc`
compiles the migration for the native quiesce fixture. The fixture quiesces
a live eventfd, exports it through G, migrates the staged arena object, and
checks that the BTF-selected `count` field was copied. Admitted BPF programs
read both `count` and the new field, increment them in the staged object, and
read back the result. A concurrent zero-value write on the same live FD stays
blocked by the route gate during migration and candidate execution. The fixture
discards the dirty candidate, resumes the native route, confirms that the
write completes, and checks the original count. The runner uses four vCPUs
and writes small raw logs to `results/m3-component-version-gate-20261004/`; build
outputs stay in `.build/m3-g-migrate/`. The generated result is in
`VERSIONED-UPGRADE.md`.

Run `sh experiments/m3-components/run-pipe-version-kvm.sh` to migrate the
owned `pipe_buffer` array from a quiesced pipe. The runner checks that the old
arena BTF layout hash equals the discovered component's owned type version
in the pinned canonical manifest, generates the added-field migration, and stages the array with the
`pipe_inode_info.bufs` pointer updated. Admitted BPF checks that the selected
buffer is reachable through the owner and mutates it while a pipe write is gated.
Static diagnostic accessor C is compiled for old/new layout constants emitted
by the C++ BTF tool, using BTF-selected scalar fields and the owner pointer. The workload publishes
an old-layout package at L1 epoch 1, a migrated package at epoch 2, and a fresh
old-layout package at epoch 3 for rollback. One loaded BPF caller reads through
the L1 root-call kfunc at every epoch. The caller's complete kfunc types are
generated from the guest BTF to satisfy libbpf's type matching. Each package
uses separate arena/root maps and an admission grant; grants are consumed on
publication, so rollback loads and seals a fresh package. After rollback,
G releases the original graph and native pipe reads verify its bytes. The
same guest injects a generated migration failure after eight entries and
checks native recovery.
The evolved BTF keeps the name `pipe_buffer` and its type ID; all existing
pointer and typedef references still target it. Same-name growth of an embedded
value is refused because it would require updating the enclosing layout.
The runner renders its measured results with `pipe_version_report.py`; run it
with `--run <raw-kvm-directory> --out <report.md>` to reproduce the report.
Latest successful raw output is
`results/m3-version-publication-20261004/kvm-final/`; the same run's canonical
census reproduces the committed manifest exactly. Earlier prototype, caller
context and consumed-admission failures remain beside it. The generated
packages are diagnostic accessors over the exported live graph; they do not
replace the original pipe read/write methods. That source provider's
lock/wait/wake and lifetime imports remain unresolved. Arena compat provides
isolation, not verification of the migrated graph. No compiled kernel function
or composed BusyBox count changes in this step.

The bulk ownership rerun and its automatically generated before/after delta
are in `results/m3-bulk-ownership-20261004/`. Whole-IR outputs reuse
`.build/m3-discovery-inputs/ownership/`; the P inventory is reused from
`.build/m3-discovery-inputs/ops-callback/`. The superseded ownership output was
removed; large IR stays outside `results/`. All BTF type-version entries are
unchanged. The existing G publication/rollback guest is rerun against the
new manifest in `results/m3-bulk-ownership-20261004/kvm/`. These new
assignments are static candidates, not compiled or composed kernel functions.

## Field ownership interface for lane U

`field-ownership.tsv` is generated from the manifest and the pinned BTF,
keyed by `(object_type, type_version, field)`. It includes `owning_component`,
`status`, `reason`, exact BTF type/bit offset/bitfield width, image-local BTF
type IDs, observed writer functions/sources and `overlapping_fields`.
The observed field and
unresolved offset inventory is complete; fields absent from it have no
observed ownership declaration. Excluded out-of-bounds accesses retain their
separate generated view.

A field's exact writers in one known source identify a
`single_source_candidate` for its discovered object component. This is a
field-level result: other fields of the same struct may remain ambiguous.
Multiple or unknown writer sources, mismatched type versions and missing or
conflicting or overlapping BTF field layouts leave `owning_component` empty. Resolved fields
without observed writers are `no_writer`. Candidate ownership does not prove
exclusive ownership, aliasing, lifetime or synchronization.

U reads the generated TSV and selects only `single_source_candidate` rows
for the component and layout version. Ambiguous rows retain no selected owner. Field write
declarations still need the target image's BTF offsets, sizes and types
checked; these rows are analysis data and do not themselves grant writes.
`FIELD-OWNERSHIP.md` reports the generated status counts. Raw summary, tests
and the unchanged canonical census rerun are in
`results/m3-field-ownership-20261004/`. The latest executed G upgrade remains
`results/m3-bulk-ownership-20261004/kvm/`.

## Named union field ownership

Field owner publication also checks every named BTF member's storage range,
including members without observed writes. Anonymous union aliases remain
ambiguous even if each name separately has one writer source.
`overlapping_fields` retains the other member names as generated evidence.
The check uses BTF sizes and bitfield widths; equal starts detect pointer
aliases without guessing pointer width. Empty structs and zero-length arrays
occupy no bytes and do not create aliases. Unknown-size interiors remain
unproved. Regression tests distinguish empty members from missing size
information, retain adjacent fields and exclude aliases through the U reader.

`results/m3-union-ownership-20261005/` contains the canonical rerun and
generated field delta. Four fields acquire an explicit overlap reason;
two previous candidates lose their selected owner. The 8,921 rows now contain
5,796 candidates (-2), 2,277 ambiguous (+2) and 848 without writers (unchanged).
U's current generator still emits 3,325 scalar declaration inputs: the two
removed candidates were aggregate fields, which U already excludes.
The complete manifest is unchanged: 1,266 components, 15,064 typed imports,
581/1,031 BusyBox assignments and the same BTF hashes. This step adds no
compiled or composed functions; latest real four-vCPU G upgrade/rollback
evidence remains `results/m3-bulk-ownership-20261004/kvm/`.

### Pointer-array interiors

`field-ownership --elf <matching-image>` reads the ELF ABI's pointer width
because raw BTF omits it. This sizes pointers through qualifiers and typedefs
and fixed arrays of pointers. No width is inferred from the build host or
neighbouring fields; without an ELF, these sizes remain unknown. Empty structs
and flexible arrays still occupy zero declared bytes. This first publication
used the ELF option for field ranges; the whole-IR join now uses the same
helper for array element boundaries, as described below. Type hashes are
unchanged by the ABI input.

The canonical rerun in `results/m3-pointer-overlap-20261005/` finds one missed
overlap: `maple_range_64.meta` aliases the tail of the pointer array `slot`.
Its selected candidate owner is removed. The table retains 8,921 rows:
5,795 candidates (-1), 2,278 ambiguous (+1), 848 without writers (unchanged).
The ELF32/ELF64 regression checks pointer-array interior aliases, adjacent
members, unknown sizes and unchanged hashes. All discovery tests pass.
U's 3,325 scalar declaration inputs are byte-identical: the removed field is
an aggregate. Manifest counts remain 1,266 components, 15,064 typed imports,
581/1,031 BusyBox assignments. No compiled, verifier or composed gain is
claimed; the existing four-vCPU G evidence above is the latest live trial.

### Pointer-array offset recovery

`discover --elf <matching-image>` uses that same ABI width when joining
exact IR offsets to pointer-array element boundaries. Qualifiers, typedefs,
nested arrays and anonymous aggregates reuse the existing BTF traversal.
Offsets between elements or beyond the fixed extent remain unresolved, and
an offset matching another union member cannot select the array field.
Without an ELF, pointer strides remain unknown.

The canonical rerun in `results/m3-pointer-array-20261005/` resolves six
offsets into already observed pointer-array fields and returns one formerly
named union alias to ambiguity. Resolved offsets move 115 to 120; unresolved
offsets move 221 to 216. The generated delta names every affected access.
Merged field accesses reduce the ownership table to 8,915 rows (-6):
5,795 candidates (unchanged), 2,272 ambiguous (-6), 848 without writers
(unchanged). U's 3,325 scalar declaration inputs remain byte-identical.
All four discovery tests pass, including an ELF32/ELF64 whole-join regression.
Type hashes, read/write version sets, member functions, exports/imports,
ops-table assignments and all BusyBox assignments remain unchanged:
1,266 components, 15,064 typed imports, 581/1,031 BusyBox assignments.
No compiled, verifier or composed gain is claimed; latest live upgrade and
rollback evidence remains the four-vCPU G run cited above.

## Exact pointer forwarding

Pointer store/reload forwarding requires AA must-alias slots; a may-alias
reload cannot establish an exact field. Straight-line forwarding also stops
at any possible slot modification, including atomics and memory intrinsics.
`python3 tools/ownership/test_forward_ir.py <ownership.so>` reproduces the
previous false positives and checks exact reloads and pointer chains.

The whole canonical IR rerun in `results/m3-exact-forwarding-20261004/`
removes 17 unsupported exact-access records (five distinct field/function/direction
relations) and six component read-version entries. Component, table, import
and BusyBox counts stay unchanged. Field owner candidates move from 5,799 to
5,800; ambiguity moves from 2,294 to 2,293 when the unproved competing writer is
removed. These remain static candidates, not write authority. The generated
record, access and field deltas retain the affected functions without a
hand-maintained list. All BTF versions are unchanged, so the latest existing
four-vCPU G migration/rollback evidence still applies to those layouts.
No new runtime or verifier gain is claimed. The corrected ownership TSV
replaces its superseded input in `.build/m3-discovery-inputs/ownership/`.

## Debug field extent recovery

E2 names an offset only when one named debug member contains it. The preceding
member is insufficient: padding, addresses beyond a member, empty structs and
overlapping anonymous members stay as raw offsets for the BTF join. A
zero-extent array's exact declared base retains its name, with no assumption
about capacity; later offsets need separate allocation evidence.
`test_field_bounds_ir.py` reproduces the old padding, one-past, empty-member
and flexible-interior misnaming, while retaining real members and the
flexible-array base. Existing pointer-forwarding, bulk and lock tests pass,
as do all four discovery tests.

The canonical rerun in `results/m3-field-bounds-20261005/` renames 1,362 exact
records and retains 119,366 unchanged; 35 additional bulk records no longer
collapse under an incorrect shared field name. Candidate components move
1,266 to 1,264 (815 single-source, 440 shared, nine table-only), typed imports
15,064 to 15,033. Assigned tables move 1,004 to 1,005, of which 1,003 are
BTF-typed. BusyBox coverage stays 581/1,031; multiple assignments fall 248 to
246. All BTF hashes are unchanged. The generated field table has 8,922 rows:
5,789 owner candidates (-6), 2,287 ambiguous (+15), 846 without writers (-2).
U's 3,325 scalar inputs are byte-identical. Nominal out-of-bounds offsets
move 61 to 335; variable-sized tails and other object instances may be valid
natively, so these are unassigned layout evidence, not native memory errors.
Generated record, field, component and BusyBox deltas retain the changes.
The corrected TSV replaces its previous input in `.build/m3-discovery-inputs/`;
the temporary duplicate is removed. This changes static candidate evidence,
with no compiled, verifier or composed gain. Latest four-vCPU G evidence
remains `results/m3-bulk-ownership-20261004/kvm/`.

## Object-array member recovery

For a struct GEP with a member path, E2 computes the displacement within the
selected object using LLVM's DataLayout and offset routine. The first index
selects the object; constant, negative and dynamic selectors do not change
its field layout. Every inner index must still be constant, including an
inner index that reuses the object-selector variable. A GEP selecting only
an object address is not normalized into a member. This is analysis of field
identity, not a proof of object bounds or lifetime. The source IR is unchanged.
`test_object_array_ir.py` reproduces the old misnaming and missed dynamic
selectors; all five E2 and four discovery tests pass.

The canonical rerun in `results/m3-object-array-20261005/` adds 2,853 exact
access records net (1,025 removed, 3,878 added), retaining 119,738 unchanged.
Candidates move 1,264 to 1,289 (827 single-source, 453 shared, nine table-only);
typed imports move 15,033 to 16,201. BusyBox assignments move 581 to 584/1,031,
and multiple assignments 246 to 254. All assignments and per-component
function counts are generated; median three members, maximum 984.
Four table owners become tied and remain unassigned; six table assignments
change. Assigned tables move 1,005 to 1,001, of which 999 are BTF-typed.
Nominal excluded offsets fall 335 to 91. All BTF hashes remain unchanged.

The generated ownership table now has 9,037 rows: 5,873 owner candidates
(+84), 2,325 ambiguous (+38), 839 without writers (-7). U's scalar declaration
inputs move 3,325 to 3,373 (+48); these are inputs, not installed authority.
Generated record, field, table, component, declaration and BusyBox deltas
retain each change. The corrected reusable ownership input replaces the
previous TSV; the temporary duplicate is removed. No compiled, verifier or
composed gain is claimed. Latest live upgrade/rollback evidence remains
`results/m3-bulk-ownership-20261004/kvm/` (four vCPUs, diagnostic accessors;
arena compat provides isolation, not verification).

## Exact first-field paths

E2's exact field matching now strips pointer casts only. LLVM's
`stripPointerCasts()` also removes all-zero GEPs: it erased an explicit first
member path, and could attribute a nested first-member access to the outer
member. The same path-preserving rule applies to stored-pointer forwarding,
escapes and instrumentation offsets. A whole-object address without a member
path still establishes no exact first-field access.
`test_first_field_ir.py` fails with the previous plugin and passes after the
fix: direct reads/writes, an atomic access and cast/store/reload forwarding
retain the first field; unused member GEPs cannot turn separate base accesses
into field evidence, and nested accesses retain the inner type.

The canonical rerun in `results/m3-first-field-20261005/` is byte-identical
for the reusable E2 TSV, decompressed manifest, field table and U's scalar
declaration inputs. This optimized linked IR has no affected access records.
All six E2 and four discovery tests pass. Counts remain 1,289 components
(827 single-source, 453 shared/unresolved, nine table-only), 16,201 typed
imports, 584/1,031 assigned BusyBox functions, and 9,037 field rows (5,873
owner candidates, 2,325 ambiguous, 839 without writers). U retains 3,373
scalar inputs, not installed authority. All BTF layout versions are unchanged.
The duplicate whole-IR output is deleted after comparison. Measured census,
compiled, verifier and composed gains are zero. The latest four-vCPU live
upgrade/rollback remains the diagnostic G trial cited above.

## Constant byte member recovery

E2 reuses P's typed object-selector rule for ordinary memory accesses. A
constant byte GEP rooted in an explicit struct-array element address names a
field only at an LLVM member boundary within that struct's allocated layout.
Zero-size members, padding, interior offsets, negative/one-past offsets,
dynamic byte offsets and opaque bases establish no match. Constant, negative
and dynamic object selectors preserve the chosen object's layout; they do
not prove bounds or lifetime. Pointer casts and exact slot reloads retain the
member path. The existing typed GEP still supplies bulk range analysis.
`test_byte_members_ir.py` fails with the preceding plugin and passes with
this rule; seven E2 and four discovery tests pass.

The canonical rerun in `results/m3-byte-members-20261005/` adds 161 exact IR
access records without removing any. Components move 1,289 to 1,290 (828
single-source, 453 shared/unresolved, nine table-only); the new candidate is
`gate_struct`, with four member functions. Sixteen component records change.
Typed imports move 16,201 to 16,213; unresolved imports move 203 to 204.
All table assignments and all 584/1,031 BusyBox assignments remain unchanged.
Median/max members remain three/984; all BTF layout hashes are unchanged.
The field publication moves 9,037 to 9,042 rows: 5,878 owner candidates (+5),
2,325 ambiguous and 839 without writers. Existing field statuses and owners
do not change. U scalar inputs move 3,373 to 3,377 (+4); eight rows added and
four removed include updated writer sets. These are declaration inputs,
not evidence of admission or exclusive ownership.

Raw records also expose whole-link LLVM type folding: for example, a
compression-table write carries the nominal `acpi_subtable_header` type.
This rule recovers an exact IR offset, not the original source type. The
manifest and generated report now state that matching a nominal BTF layout
does not prove semantic object identity. Ownership remains candidate
analysis; BTF type recovery remains an open obligation. All field, component,
import and declaration deltas are generated. The corrected reusable E2 TSV
replaces its predecessor and the duplicate is deleted. Compiled, verifier and
composed gains are zero. The latest live upgrade/rollback remains
`results/m3-bulk-ownership-20261004/kvm/`: four vCPUs, diagnostic accessors;
arena compat provides isolation, not verification.

## Source pointer type recovery

Whole-IR E2 reads empty-expression, single-location pointer `dbg.value`
records. Struct source names, including the outer typedef name over an
anonymous struct, supplement the LLVM GEP layout. Object selectors inherit
that evidence through identical struct GEPs. A unique source type can replace
a folded LLVM name only when its allocation size and every LLVM member span
match the debug layout. An already agreeing source/LLVM name needs matching
allocation size: native bitfields can share LLVM storage. Expressions,
fragments, empty locations, pointer-to-pointer and incomplete object types
supply no type recovery. No IR or bytecode is rewritten.

Multiple compatible source views or a source layout mismatch leave the
nominal access explicit and mark its writer type ambiguous. Manifest schema
10 carries `ambiguous_type_writers`; `type-ambiguities.tsv` is generated.
A field with any such writer selects no owner in the publication consumed by
U, and a component with such fields remains shared/unresolved. TBAA's explicit
access type remains the stronger evidence when present. Source types remain
additional compiler evidence; aliases, object lifetime and synchronization
are unproved. P's typed table-binding sites still use their existing analysis.

The regression reproduces the folded-name error, conflicting views, layout
mismatches and empty debug locations; all eight E2 and four discovery tests
pass. The first whole-IR run exposed a null debug location and crashed;
its partial inventory was discarded, a guard/regression added, and the
complete pass rerun. The successful raw run is
`results/m3-source-types-20261005/`, including the original failure log.
The compression-table writes formerly grouped under `acpi_subtable_header`
now use the source `HUF_DEltX1` type. All data and deltas are generated.

Components move 1,290 to 1,605: 1,113 single-source, 482 shared/unresolved,
ten table-only. 322 candidates appear and seven disappear; 840 component
records change. Median/max members move three/984 to two/769. Typed imports
move 16,213 to 17,083; unresolved imports 204 to 213. Table assignment counts
remain 1,001 (999 BTF-typed), with one owner reassigned. BusyBox coverage
remains 584/1,031; 61 assignments change and multiple assignments move
254 to 256. All BTF layout hashes are unchanged. Exact IR records have
6,006 additions and 6,022 removals, with 104,201 unchanged; bulk records
move 12,388 to 12,396 across 1,625 functions.

The field table moves 9,042 to 9,708 rows: 6,444 owner candidates (+566),
2,390 ambiguous (+65), 874 without writers (+35). All 300 fields with source
ambiguity publish no selected owner; 291 name that reason, while nine retain
unresolved-field reasons. Existing statuses include 121 candidate-to-ambiguous
and 97 ambiguous-to-candidate changes after source identities are separated.
U scalar inputs move 3,377 to 3,816 (+439), with 541 added and 102 removed
rows. These are declaration inputs, not admission or execution counts.
The corrected reusable E2 TSV replaces its predecessor; duplicate extracts
and the extra TSV are deleted. Compiled, verifier and composed gains are zero.
The latest live upgrade/rollback remains
`results/m3-bulk-ownership-20261004/kvm/`: four vCPUs, diagnostic accessors;
arena compat provides isolation, not verification.

## Fixed-array field recovery

The BTF join resolves an exact IR offset at an element boundary of a
fixed-size array to that named array field. It uses the BTF element size and
fixed extent, including typedefs, nested arrays and anonymous aggregates.
The join does not enumerate elements, so large arrays do not expand the
inventory. Every matching member participates: a scalar alias overlapping
an array remains ambiguous. Unknown pointer strides, flexible extents,
one-past offsets and positions between element boundaries establish no array
match. `test_array_offsets.py` exercises these cases and the ownership join.

The canonical rerun in `results/m3-array-field-20261005/` recovers 21 offset
matches and returns six former unique matches to ambiguity, for 100 to 115
resolved offsets. Unresolved offsets move from 240 to 221. Element accesses
merge into their containing field, so the ownership table moves from 8,941
to 8,921 rows: 5,798 candidates (-2), 2,275 ambiguous (-18), 848 without
writers (unchanged). Its entries retain the array's full BTF type and base
offset; this does not declare scalar writes through an array or grant write
authority. All 1,266 components, 15,064 typed imports, 581/1,031 BusyBox
assignments and BTF hashes are unchanged. This static join adds no compiled
or composed functions; latest four-vCPU G migration evidence remains
`results/m3-bulk-ownership-20261004/kvm/`.

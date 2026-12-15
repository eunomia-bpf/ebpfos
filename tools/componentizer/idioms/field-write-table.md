# Whole-image field-write build output

```sh
python3 tools/compiler.py idioms build-field-write-table \
  .build/u-field-write-table/field-write-table .build/u-clean-libbpf/libbpf.a
.build/u-field-write-table/field-write-table \
  --input /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux \
  --table .build/u-field-write-table/fields.tsv --report writes.tsv \
  --load-table .build/u-field-write-table/load.tsv
```

The C++ tool reads the entire module once. `fields.tsv` groups exact
`btf_id, offset, size` triples by source function. Before loading, pass named
rows and the **final** libbpf function records to
[`ebpfos_bind_field_authority`](field_authority.h); its output supplies
`func_info_idx` in `bpf_prog_load_opts` before `BPF_PROG_LOAD`. The C loading
adapter reads `load.tsv` and prepares that table plus `BPF_F_EBPFOS_COMPONENT`.
Kernel `094d11884` checks
the active function against that exact owner before granting a write; another
global's rows grant nothing. Do not use the old `reserved=0` recipe or merge
linked functions' permissions. IDs belong to the loading image's BTF, without
deduplicating/renumbering it. The generic verifier checks stored values,
types, bounds and modeled lifetimes; the destination-only hook is removed.
Field declarations establish neither argument trust nor nullability.
New WK L1 source runs generate the table against the selected descriptor BTF
and pass it to the loader; stock and older frozen snapshots retain their
recorded interface. Verdict-cache inputs include the authority table.
The admission delta remains pending.

`--write-types FILE` additionally emits a type inventory with columns
`function, instruction, btf_id, type, source` (tab-separated). It retains
source-described record types for dynamic indices and wide copies independently
of the exact field table. An unresolved destination has `btf_id=0`; calls and
opaque memory effects are separate unresolved rows. A fixed span outside a
leading object does not identify that object as the enclosing write owner.
This is input collection for option F, without field grants, pointer facts or
an F reliance record. [Whole-image comparison and CSV](../../../archive/experiments/u-imports/written-types-20261026/analysis.md).

When an equal-sized LLVM GEP record name conflicts with an original argument's
debug record, the type inventory withholds that inferred name, including through
pointer joins. Layout sharing and explicit source casts can produce the same
optimized IR; neither supplies nominal identity from the GEP spelling alone.
Independent argument/global bindings remain available, and otherwise the write
stays unresolved. Ordinary exact declarations retain their earlier behavior and
their nominal-type limitations. The corrected F inventory is required before
new type-wide permissions are requested. [Whole-source and frozen-list
comparison](../../../archive/experiments/u-imports/wave15-20261027/analysis.md).

The opt-in `effects/type_authority.cpp` candidate consumes that original
inventory, the existing exact table and a table of requested destinations:

```sh
clang++-18 -O2 -std=c++17 tools/componentizer/effects/type_authority.cpp \
  -o /var/tmp/type-authority
/var/tmp/type-authority original-types.tsv original-fields.tsv requests.tsv \
  candidate-fields.tsv candidate-tiers.csv
```

It preserves every exact original declaration and adds a request only when
that function's original source-written type set contains the requested BTF
type. Unresolved destinations and callee effects add no types. The candidate
table uses the existing pre-load binder above; the separate CSV names only
functions receiving new F authority, before admission. All IDs must refer to
the same loading image's BTF. Field bounds, pointer values, qualifiers and
modeled lifetimes remain verifier obligations. The differential contract
still compares changes against original source effects, independently of
this wider permission. The default compiler and linker do not invoke this
candidate pending whole-image gain. [KVM, source and frozen-list CSVs](../../../archive/experiments/u-imports/type-authority-20261026/analysis.md).

`load.tsv` combines scalar and full-width pointer destinations, including
precise original struct-global fields. Fixed-array indices enumerate only
the source array's member spans, even without an LLVM `inbounds` flag; L1
still checks actual offsets and values. Unknown extents, erased roots,
unions, partial pointer writes and bulk stores grant nothing. No source guard,
mask, storage replacement or non-null promotion is emitted.
[Focused product-adapter replay and key data](../../../archive/experiments/u-imports/load-authority-20261011.md).

Decoded 1/2/4/8-byte memory-destination MOVs also contribute before assembly
lowering, using the instruction lowerer's own read-only operand query.
Source per-CPU members use the original whole area's type and member offset,
matching their lowered destination. C typedef aliases compare through their
underlying layouts while qualifiers and pointer tags retain their checks.
[Source-write group and differential records](../../../archive/experiments/u-imports/source-cpu-write-authority-20261014/analysis.md).

An outlined worker may also retain an explicit aggregate GEP after its pointer
passes through an erased capture frame. For loading declarations only, match
that aggregate against its complete source debug declaration and the actual
native physical layout, then describe this store's constant in-object span.
Conflicting or missing declarations, changed layouts and foreign address spaces
remain unresolved. The active worker owns the row; no caller permission is
copied. Known symbols, including symbol arms of joins, retain their independent
native VAR, allocation and mutability checks. This supplies no pointer capability,
all-writer closure or read fact.
[Complete storage-group comparison and controls](../../../archive/experiments/u-imports/source-access-authority-20261017/analysis.md).

Direct argument fields and exact loaded pointer-field chains are supported.
No pointer trust, nullability, ownership or lifetime is invented. Pointer
representations, unions, bitfields, padding, dynamic offsets, erased addresses
and missing/changed prototypes remain unresolved. Partial scalar accesses
retain precisely the source access width; the stock checker decides whether
that width/alignment is legal. Global writes are reported separately with
exact LLVM/BTF allocation layouts; they grant no typed-pointer permission.
All source instructions, volatility and atomic ordering remain unchanged.
For load-time destination authority, a source scalar store may also span
consecutive elements of a fixed integral or enum array, including nested
arrays. The entire access must remain inside that array; pointer elements,
record padding, crossed struct members and alternate union representations
do not gain this permission. This describes the exact source write only.
The all-writer facts and instruction-width lowering keep their existing
single-element checks.
[Scalar-array writer group and controls](../../../archive/experiments/u-imports/scalar-array-writers-20261015/analysis.md).
The load table also recognizes a scalar span common to every complete union
alternative, even when those alternatives contain pointers elsewhere. Every
alternative must describe the entire span as scalar; overlapping pointers,
padding, short alternatives and unknown layouts refuse. This selects no
active union member and changes no all-writer, stored-value or pointer facts.
[Common-union writer group and controls](../../../archive/experiments/u-imports/union-scalar-writers-20261015/analysis.md).
[Landed control and messages](../../../archive/experiments/u-imports/typed-store-landing-20261010.md)
exercise actual global contracts and final function ownership; the eight host
binding checks are diagnostics, separate from the KVM matrix.

`writes.tsv` includes every scalar/atomic store and memory intrinsic, including
unresolved sites. Run after instruction lifting/memory lowering to include
stores those rules expose. This output alone proves no admission; WK must
consume it and report the before/after whole-image count and representative
KVM differential result.

## Pointer authority and all-writer candidates

The read and pointer-write reports (`--writer-bounds FILE` with suffixes
`.reads.tsv` and `.pointers.tsv`) also record whole pointer accesses to
an anonymous union inside a structure, including records embedded in
arrays or larger structures. When every named arm
has the same pointer type ID at offset zero, one slot such as
`{left,right}` names all alternatives in declaration order. Its offset
is relative to the containing structure. The read keeps
`unresolved_storage=1`. Each write pairs `unresolved_union_alias/` with
the same value obligation used for ordinary pointer stores. For example,
`unresolved_union_alias/null` records an explicit clear, while
`unresolved_union_alias/verify_nonnull_pointee` still requires a checked
pointee. Neither observation selects an active member, proves a
lifetime, or contributes to pointer authority or non-null candidates.

Add `--pointer-table pointers.tsv --nullability facts.tsv` to analyze original
pointer writes across the same complete input module. Pointer authority stays
grouped by source function and includes the stored value's proof obligation.
Both normal and atomic writers are included. Initializers (including implicit
aggregate zero), partial writes, unknown aliases, bulk operations and unresolved
assembly/external writers affect the nullability candidates. A poison integer
address is not a non-null pointee proof.
Per-CPU initializers include the source constants retained when templates become
external symbols. Both original and exposed templates contribute at the matching
native CPU-area field offset, as GS stores do; this source accounting allocates
no storage and supplies no publication or non-null proof.
Data used only as retained initializer evidence keeps its definition with LLVM
`available_externally` linkage and source debug metadata. The field reader uses
those declarations too; avoiding an emitted allocation must not discard NULL,
poison, pointee or phase obligations.
Nullability is keyed by the BTF struct that declares the pointer member, not
by a writer's enclosing object view. Embedded structs and arrays of those
structs contribute to that same member; all elements of a pointer array
contribute to its containing member's single fact. The pointer-authority table
keeps the original destination type/offset and adds `field_btf_id`,
`field_offset` and `canonical_field` to identify the shared fact. Scalar and
load-authority output retains the original object view.
Bounded array writers also contribute their stored value to that shared fact.
The compiler must prove every signed index lies in its source array; an
`inbounds` GEP alone is insufficient. One source instruction contributes once
per declaring field, while the diagnostic pointer table retains each possible
destination span. Unknown indices and partial pointer writes remain unknown
writers. Scalar/loading permissions and executable instructions are unchanged.
[Bounded-writer controls and CSV](../../../archive/experiments/u-imports/bounded-pointer-writers-20261012.md).
`integer_addresses` counts resolved integer-origin writes/initializers,
including mixed pointer joins and GEP/freeze propagation. Nonzero metadata on
an unproved load or call supplies no source-pointee candidate. The emitted
`integer_address_not_pointee` or `unproved_pointer_origin` obligation grants
no value capability; the generic store checker still decides admission.

An unchanged native-width `ptrtoint` word is traced back to its original
pointer operands before classifying the stored value. Select/PHI alternatives
must all be exact and grounded; arithmetic, changed widths, reloads, integer
freeze and other address spaces supply no pointer evidence. Every recovered
operand still needs its own source origin and NULL proof at the store, followed
by the verifier's pointee/lifetime checks. This does not close initialization,
publication or replacement, and does not grant a field-read fact.

`candidate_nonnull` is source evidence only. `effective_nullable` remains true
until L1 has checked every reached writer and construction/publication state;
this output cannot promote read types or serve as a per-program non-null
promise. Missing fields default nullable. Recognized source and lowered
assembly writes both contribute; opaque assembly remains an unresolved
writer. Whole-image analysis is needed to collect every writer.

For source GS stores, the decoded operand must describe a CPU template:
an original per-CPU symbol, or the matching immediate per-CPU pointer qualifier
on a loaded field/global or formal. An ordinary record type cannot identify
the selected destination. Unresolved bases remain unknown writers. This role
does not establish the CPU instance, NULL, executable index or lifetime; the
existing verifier checks still apply to each actual selection and write.
[Control and whole-image analysis](../../../archive/experiments/u-imports/pointer-field-facts-20261010.md).
[SSA-origin correction and focused core checks](../../../archive/experiments/u-imports/pointer-origins-20261010.md).

Stores and normal-return address facts use the same source proof as argument
contracts: actual dominating NULL branch edges, bounded object addresses,
checked BTF argument roles, closed caller facts and closed global pointer cells.
Earlier NULL checks and Boolean conjunctions apply to each exact selected SSA
value; a different load cannot reuse the check. LLVM optimization-only
`nonnull`, `dereferenceable` and assumption metadata supply no proof.
Add `--complete-image` only for the complete source image; otherwise caller
closure is limited to private definitions. Physical calls and unresolved
machine writers remain accounted. `FIELD_NONNULL_SOURCE` reports argument
facts and fixed-point rounds, without changing effective field nullability.
[Shared source proof, counterexample and CSV](../../../archive/experiments/u-imports/field-source-nonnull-20261012.md).

## Construction values at normal return

`--postconditions FILE` (with `--pointer-table` and `--nullability`) reports
per-instance pointer-field values established on every reachable normal return.
[The C++ analysis](pointer_field_postconditions.h) joins branch states, follows
loops to a fixed point without a work cap, and invalidates values after
possibly overlapping writes or calls. Exact full-width pointer stores establish
new values; partial/integer writes, bulk effects, conditional atomic updates
and opaque assembly do not. Re-entering an SSA definition cannot reuse a value
saved by an earlier iteration. Basic alias analysis uses exact offsets and
source contracts, without importing type-based/scoped alias metadata.

Rows retain the exact formal or global instance and original field identity;
array instances are separate even when they share a field's nullability fact.
A nonzero-address result must hold at every return and retains source versus
integer versus unknown origin. No row establishes a pointee or live reference.
These are sequential construction obligations, conditional on exclusive object
access; all callers, writers, publication/escape and lifetime still need checks.
The existing authority/nullability tables stay unchanged, and `read_promotion`
is always zero. [Core results and CSV](../../../archive/experiments/u-imports/constructor-postconditions-20261012.md).

`--construction-calls FILE` instantiates those values at actual direct calls,
independently of `--postconditions`. Caller BasicAA distinguishes fixed stack
allocations and defined static objects when callee formals alone may alias.
Rows retain both source/canonical field identities, caller/location, known
storage, normal returns and source/NULL/integer/unknown value classes. Opaque
allocations and loaded roots remain unresolved. The input IR and default
tables remain unchanged; no row supplies a pointee, publication, lifetime,
concurrent stability or reader fact. [Rule, core counterexample and CSV](../../../archive/experiments/u-imports/construction-calls-20261012.md).

After typed-global publication, `ebpfos.typed.object` formals can retain
pointer-role annotations while unused physical formals lose their original
pointer types. If the whole native FUNC signature no longer matches, the
existing layout-only source matcher can still identify that writer's complete
declared object and exact source destinations. This contributes field-table
rows only; it creates no callable ABI, pointer capability, non-nullness,
stored-value or lifetime fact. Unmarked annotated formals retain the existing
refusal. Preserve prepared-source authority as well as terminal-source rows:
lowered bitmap writes can lose their earlier source footprint. The
[RT group and controls](../../../experiments/rt-live/entry-types-analysis.md)
retain both omissions and their actual KVM checks.

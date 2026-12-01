# Generated component discovery

Source: pinned canonical linked IR, matching BTF, E2 field-access
analysis, P exact ops-table stores, and the 1,012-function BusyBox trace set.

- Versioned candidate components: **1608**; single-source
  writer candidates: **1114**; shared or
  unresolved writer types: **484**;
  typed table-only candidates: **10**.
  BTF typedefs name **131** anonymous struct layouts.
- Functions per component: median **2**;
  maximum **769**. Every component's count is in `components.tsv`.
- Struct fields with exact recorded accesses: **9510**;
  **2053** fields have writers in multiple source files.
  **300** fields have writers with
  conflicting or layout-mismatched source pointer types (`type-ambiguities.tsv`);
  their field ownership publication selects no owner.
  **69** exact IR offsets resolve to a unique named BTF field,
  including anonymous aggregates and fixed-array element boundaries;
  `resolved-offsets.tsv` records those matches.
  **233** exact E2 offsets lack a BTF field name and are listed
  separately in `offset-accesses.tsv`; they remain type-level writer evidence.
  **100** offsets exceed their BTF object size;
  `out-of-bounds-offsets.tsv` retains them without claiming field ownership.
  This is the nominal layout size: variable-sized tails and other object
  instances can be valid natively, but the offset alone does not name a field.
  **126** direct ops-table stores resolve to
  exact BTF fields, including indexed struct-array elements.
  **12442** bulk field-access records across
  **1636** functions come from constant-size
  memcpy/memmove/memset ranges with exactly matching pointer bases.
  `bulk-accesses.tsv` records range and field offsets; partial overlaps count
  as field accesses. Unknown lengths and unrelated bases do not establish them.
- Binding-evidenced ops-table candidates: **994**; unassigned or tied tables:
  **1633**.
  Of the bound candidates, **144** have a direct
  store, **533** have an exact typed initializer field,
  and **851** occur in a global initializer;
  **785** table definitions have no observed binding.
  Of those, **266** have only
  compiler-retention references, not runtime registration evidence.
  **990** assigned tables have a unique BTF type
  corroborated by callback slots, nominal IR type, or BTF binding fields;
  callback matching resolves C typedef aliases while retaining qualifiers
  and underlying types; object layout versions retain the original BTF names.
  **206** use a nominal IR type
  checked against every BTF slot (opaque callbacks require another exact slot);
  the rest remain untyped candidates.
  **98** table owners follow an exact
  IR store into a matching BTF field; **528**
  follow a typed initializer field; **11**
  use matching BTF table fields, direct registrar writes and callback object types.
  **220** are self-typed static descriptors
  with a real initializer binding and no competing typed owner.
  Remaining links use writer overlap.
  **1** callback symbols are IR declarations
  across **1** component links;
  they are imports, not local members or exports (`external-slots.tsv`).
  **11** tables have multiple typed field targets and no single assignment.
  **1** tables have a typed field target conflicting with writer overlap.
- BTF-typed cross-component import edges: **17138**;
  unresolved type edges: **190**.
  **9401** of
  **11465** distinct BTF function signatures carry named object
  type versions at their interfaces.
- Direct callback registration sites: **103**
  across **91** distinct registrar/API/argument/callback tuples;
  BTF-typed: **61**;
  typed sites crossing component candidates: **7**.
- BusyBox functions assigned to at least one candidate: **579/1012**;
  assigned to multiple: **251**;
  unassigned: **433**.
- IR writer type names without a unique matching BTF layout: **27**;
  excluded from component candidates.

## Largest candidate components

| Object type | Member functions | Ops tables | Ownership |
| --- | ---: | ---: | --- |
| `list_head` | 769 | 3 | shared_or_unresolved |
| `task_struct` | 697 | 9 | shared_or_unresolved |
| `trace_event_call` | 433 | 208 | shared_or_unresolved |
| `inode` | 265 | 43 | shared_or_unresolved |
| `pt_regs` | 258 | 0 | shared_or_unresolved |
| `trace_event` | 238 | 221 | single_source_candidate |
| `device_attribute` | 207 | 176 | shared_or_unresolved |
| `perf_event` | 154 | 0 | shared_or_unresolved |
| `seq_file` | 130 | 0 | shared_or_unresolved |
| `rq` | 124 | 2 | shared_or_unresolved |
| `file` | 123 | 2 | shared_or_unresolved |
| `ma_state` | 115 | 0 | shared_or_unresolved |
| `hlist_node` | 107 | 0 | shared_or_unresolved |
| `vm_area_struct` | 99 | 7 | shared_or_unresolved |
| `bpf_insn` | 96 | 25 | shared_or_unresolved |

`manifest.json.gz` holds every BTF struct layout hash, exact field
reader/writer set, component member,
typed export/import, read/write type-version set, associated ops table,
per-signature referenced object type versions,
cross-component import edge and BusyBox assignment. `components.tsv`,
`field-accesses.tsv`, `bulk-accesses.tsv`, `offset-accesses.tsv`, `resolved-offsets.tsv`,
`cross-imports.tsv`, `unresolved-imports.tsv`,
`unassigned-ops.tsv`,
`callback-registrations.tsv`, `shared-types.tsv` and `busybox.tsv`
are generated views.
`field-ownership.tsv` and `FIELD-OWNERSHIP.md` publish field owner candidates
and ambiguity separately for workstream U's version-bound field write declarations.
`registration-stores.tsv` and `initializer-stores.tsv` record IR targets
and resolved BTF fields.
`table-evidence.tsv` separates direct stores and static bindings from
compiler-retention and call-argument references. The latter
are not treated as registration functions or component members.
Cross-component binding requires
a matching BTF function prototype; unresolved edges are kept separate.
BTF field types include callback signatures, enum values, and integer bit
offsets and widths in layout hashes;
parameter names do not affect a callable type.
Inline child struct layouts contribute to their container's version;
pointers to named types retain separate pointee versions.

Exact IR writes and typed table placements are candidate component evidence.
Linked LLVM struct names can be folded across source types. A matching
nominal BTF layout does not prove the accessed object's semantic type.
Neither proves exclusive ownership, lifetime, synchronization or safe
replacement. Table-only descriptors have no recorded runtime field writer.
Ambiguous types remain explicitly shared. This inventory makes no
compiled execution claim.

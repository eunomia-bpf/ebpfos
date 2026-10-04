# Generated component discovery

Source: pinned canonical linked IR, matching BTF, E2 field-access
analysis, P exact ops-table stores, and the 1,031-function BusyBox trace set.

- Versioned candidate components: **1243**; single-source
  writer candidates: **817**; shared or
  unresolved writer types: **417**;
  typed table-only candidates: **9**.
  BTF typedefs name **131** anonymous struct layouts.
- Functions per component: median **3**;
  maximum **941**. Every component's count is in `components.tsv`.
- Struct fields with exact recorded accesses: **8057**;
  **1417** fields have writers in multiple source files.
  **86** exact IR offsets resolve to a unique named BTF field, including anonymous aggregates;
  `resolved-offsets.tsv` records those matches.
  **222** exact E2 offsets lack a BTF field name and are listed
  separately in `offset-accesses.tsv`; they remain type-level writer evidence.
  **61** offsets exceed their BTF object size;
  `out-of-bounds-offsets.tsv` retains them without claiming field ownership.
  **126** direct ops-table stores resolve to
  exact BTF fields, including indexed struct-array elements.
- Binding-evidenced ops-table candidates: **993**; unassigned or tied tables:
  **1627**.
  Of the bound candidates, **147** have a direct
  store, **533** have an exact typed initializer field,
  and **847** occur in a global initializer;
  **782** table definitions have no observed binding.
  Of those, **266** have only
  compiler-retention references, not runtime registration evidence.
  **992** assigned tables have a unique BTF type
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
  **242** are self-typed static descriptors
  with a real initializer binding and no competing typed owner.
  Remaining links use writer overlap.
  **1** callback symbols are IR declarations
  across **1** component links;
  they are imports, not local members or exports (`external-slots.tsv`).
  **11** tables have multiple typed field targets and no single assignment.
  **1** tables have a typed field target conflicting with writer overlap.
- BTF-typed cross-component import edges: **14012**;
  unresolved type edges: **176**.
  **9263** of
  **11240** distinct BTF function signatures carry named object
  type versions at their interfaces.
- Direct callback registration sites: **103**
  across **91** distinct registrar/API/argument/callback tuples;
  BTF-typed: **62**;
  typed sites crossing component candidates: **7**.
- BusyBox functions assigned to at least one candidate: **572/1031**;
  assigned to multiple: **234**;
  unassigned: **459**.
- IR writer type names without a unique matching BTF layout: **27**;
  excluded from component candidates.

## Largest candidate components

| Object type | Member functions | Ops tables | Ownership |
| --- | ---: | ---: | --- |
| `list_head` | 941 | 5 | shared_or_unresolved |
| `task_struct` | 687 | 9 | shared_or_unresolved |
| `trace_event_call` | 433 | 208 | shared_or_unresolved |
| `inode` | 265 | 43 | shared_or_unresolved |
| `pt_regs` | 246 | 0 | shared_or_unresolved |
| `trace_event` | 237 | 221 | single_source_candidate |
| `device_attribute` | 230 | 199 | single_source_candidate |
| `perf_event` | 152 | 0 | shared_or_unresolved |
| `seq_file` | 130 | 0 | shared_or_unresolved |
| `rq` | 124 | 2 | shared_or_unresolved |
| `file` | 117 | 2 | shared_or_unresolved |
| `ma_state` | 115 | 0 | shared_or_unresolved |
| `vm_area_struct` | 99 | 7 | shared_or_unresolved |
| `super_block` | 91 | 13 | shared_or_unresolved |
| `bpf_insn` | 88 | 22 | shared_or_unresolved |

`manifest.json.gz` holds every BTF struct layout hash, exact field
reader/writer set, component member,
typed export/import, read/write type-version set, associated ops table,
per-signature referenced object type versions,
cross-component import edge and BusyBox assignment. `components.tsv`,
`field-accesses.tsv`, `offset-accesses.tsv`, `resolved-offsets.tsv`, `cross-imports.tsv`, `unresolved-imports.tsv`,
`unassigned-ops.tsv`,
`callback-registrations.tsv`, `shared-types.tsv` and `busybox.tsv`
are generated views.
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
Neither proves exclusive ownership, lifetime, synchronization or safe
replacement. Table-only descriptors have no recorded runtime field writer.
Ambiguous types remain explicitly shared. This inventory makes no
compiled execution claim.

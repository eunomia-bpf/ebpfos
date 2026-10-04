# Generated component discovery

Source: pinned canonical linked IR, matching BTF, E2 exact field-access
analysis, P ops-table inventory, and the 1,031-function BusyBox trace set.

- Versioned candidate components: **1235**; single-source
  writer candidates: **817**; shared or
  unresolved types: **418**.
  BTF typedefs name **131** anonymous struct layouts.
- Functions per component: median **3**;
  maximum **943**. Every component's count is in `components.tsv`.
- Struct fields with exact recorded accesses: **8239**;
  **1498** fields have writers in multiple source files.
- Binding-evidenced ops-table candidates: **476**; unassigned or tied tables:
  **2144**.
  Of the bound candidates, **142** have a direct
  store and **347** occur in a global initializer;
  **520** table definitions have no observed binding.
  **476** bound candidates have a unique BTF type version.
  **88** table owners follow an exact
  IR store into a matching BTF field; remaining links use writer overlap.
  **6** tables have multiple typed store targets and no single assignment.
- BTF-typed cross-component import edges: **14749**;
  unresolved type edges: **175**.
- BusyBox functions assigned to at least one candidate: **576/1031**;
  assigned to multiple: **235**;
  unassigned: **455**.
- IR writer type names without a unique matching BTF layout: **27**;
  excluded from component candidates.

## Largest candidate components

| Object type | Member functions | Ops tables | Ownership |
| --- | ---: | ---: | --- |
| `list_head` | 943 | 6 | shared_or_unresolved |
| `task_struct` | 711 | 18 | shared_or_unresolved |
| `inode` | 266 | 44 | shared_or_unresolved |
| `pt_regs` | 259 | 1 | shared_or_unresolved |
| `perf_event` | 152 | 2 | shared_or_unresolved |
| `file` | 136 | 9 | shared_or_unresolved |
| `seq_file` | 135 | 3 | shared_or_unresolved |
| `rq` | 124 | 2 | shared_or_unresolved |
| `ma_state` | 115 | 0 | shared_or_unresolved |
| `vm_area_struct` | 98 | 6 | shared_or_unresolved |
| `super_block` | 91 | 13 | shared_or_unresolved |
| `bpf_insn` | 88 | 22 | shared_or_unresolved |
| `kobject` | 79 | 1 | shared_or_unresolved |
| `cpu_hw_events` | 78 | 1 | shared_or_unresolved |
| `wait_queue_entry` | 78 | 0 | shared_or_unresolved |

`manifest.json.gz` holds every BTF struct layout hash, exact field
reader/writer set, component member,
typed export/import, read/write type-version set, associated ops table,
cross-component import edge and BusyBox assignment. `components.tsv`,
`field-accesses.tsv`, `cross-imports.tsv`, `unresolved-imports.tsv`,
`shared-types.tsv` and `busybox.tsv` are generated views.
`registration-stores.tsv` records IR targets and resolved BTF fields.
`table-evidence.tsv` separates direct
stores and static bindings from call-argument references. The latter
are not treated as registration functions or component members.
Cross-component binding requires
a matching BTF function prototype; unresolved edges are kept separate.
BTF field types include callback signatures, enum values, and integer bit
offsets and widths in layout hashes;
parameter names do not affect a callable type.
Inline child struct layouts contribute to their container's version;
pointers to named types retain separate pointee versions.

Exact IR writes are candidate ownership evidence. A single source file,
table-slot overlap or BTF type match does not prove exclusive ownership,
lifetime, synchronization, or safe replacement. Ambiguous types remain
explicitly shared. No compiled execution is claimed by this inventory.

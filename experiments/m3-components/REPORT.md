# Generated component discovery

Source: pinned canonical linked IR, matching BTF, E2 exact field-access
analysis, P ops-table inventory, and the 1,031-function BusyBox trace set.

- Versioned candidate components: **1227**; single-source
  writer candidates: **812**; shared or
  unresolved types: **415**.
- Functions per component: median **4**;
  maximum **943**. Every component's count is in `components.tsv`.
- Struct fields with exact recorded accesses: **8175**;
  **1492** fields have writers in multiple source files.
- Binding-evidenced ops-table candidates: **435**; unassigned or tied tables:
  **2185**.
  Of the bound candidates, **101** have a direct
  store and **343** occur in a global initializer;
  **520** table definitions have no observed binding.
  **435** bound candidates have a unique BTF type version.
- BTF-typed cross-component import edges: **14607**;
  unresolved type edges: **177**.
- BusyBox functions assigned to at least one candidate: **565/1031**;
  assigned to multiple: **229**;
  unassigned: **466**.
- IR writer type names without a unique matching BTF layout: **35**;
  excluded from component candidates.

## Largest candidate components

| Object type | Member functions | Ops tables | Ownership |
| --- | ---: | ---: | --- |
| `list_head` | 943 | 6 | shared_or_unresolved |
| `task_struct` | 695 | 17 | shared_or_unresolved |
| `pt_regs` | 259 | 1 | shared_or_unresolved |
| `inode` | 248 | 32 | shared_or_unresolved |
| `perf_event` | 152 | 2 | shared_or_unresolved |
| `rq` | 138 | 3 | shared_or_unresolved |
| `seq_file` | 135 | 3 | shared_or_unresolved |
| `file` | 130 | 8 | shared_or_unresolved |
| `ma_state` | 115 | 0 | shared_or_unresolved |
| `bpf_insn` | 88 | 22 | shared_or_unresolved |
| `vm_area_struct` | 82 | 2 | shared_or_unresolved |
| `kobject` | 79 | 1 | shared_or_unresolved |
| `cpu_hw_events` | 78 | 1 | shared_or_unresolved |
| `wait_queue_entry` | 78 | 0 | shared_or_unresolved |
| `page` | 77 | 0 | shared_or_unresolved |

`manifest.json.gz` holds every BTF struct layout hash, exact field
reader/writer set, component member,
typed export/import, read/write type-version set, associated ops table,
cross-component import edge and BusyBox assignment. `components.tsv`,
`field-accesses.tsv`, `cross-imports.tsv`, `unresolved-imports.tsv`,
`shared-types.tsv` and `busybox.tsv` are generated views.
`table-evidence.tsv` separates direct
stores and static bindings from call-argument references. The latter
are not treated as registration functions or component members.
Cross-component binding requires
a matching BTF function prototype; unresolved edges are kept separate.
BTF field types include callback signatures and enum values in layout hashes;
parameter names do not affect a callable type.
Inline child struct layouts contribute to their container's version;
pointers to named types retain separate pointee versions.

Exact IR writes are candidate ownership evidence. A single source file,
table-slot overlap or BTF type match does not prove exclusive ownership,
lifetime, synchronization, or safe replacement. Ambiguous types remain
explicitly shared. No compiled execution is claimed by this inventory.

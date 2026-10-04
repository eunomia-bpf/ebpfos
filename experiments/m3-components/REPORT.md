# Generated component discovery

Source: pinned canonical linked IR, matching BTF, E2 exact field-access
analysis, P ops-table inventory, and the 1,031-function BusyBox trace set.

- Versioned candidate components: **1227**; single-source
  writer candidates: **812**; shared or
  unresolved types: **415**.
- Functions per component: median **4**;
  maximum **957**. Every component's count is in `components.tsv`.
- Associated ops tables: **633**; unassigned or tied tables:
  **1987**.
- BTF-typed cross-component import edges: **15005**;
  unresolved type edges: **188**.
- BusyBox functions assigned to at least one candidate: **570/1031**;
  assigned to multiple: **236**;
  unassigned: **461**.
- IR writer type names without a unique matching BTF layout: **35**;
  excluded from component candidates.

## Largest candidate components

| Object type | Member functions | Ops tables | Ownership |
| --- | ---: | ---: | --- |
| `list_head` | 957 | 11 | shared_or_unresolved |
| `task_struct` | 700 | 19 | shared_or_unresolved |
| `inode` | 262 | 37 | shared_or_unresolved |
| `pt_regs` | 261 | 5 | shared_or_unresolved |
| `seq_file` | 219 | 39 | shared_or_unresolved |
| `perf_event` | 170 | 9 | shared_or_unresolved |
| `file` | 162 | 26 | shared_or_unresolved |
| `rq` | 151 | 4 | shared_or_unresolved |
| `ma_state` | 120 | 3 | shared_or_unresolved |
| `trace_array` | 93 | 11 | shared_or_unresolved |
| `bpf_insn` | 88 | 22 | shared_or_unresolved |
| `vm_area_struct` | 88 | 5 | shared_or_unresolved |
| `wait_queue_entry` | 80 | 1 | shared_or_unresolved |
| `cpu_hw_events` | 79 | 1 | shared_or_unresolved |
| `kobject` | 79 | 1 | shared_or_unresolved |

`manifest.json.gz` holds every BTF struct layout hash, component member,
typed export/import, read/write type-version set, associated ops table,
cross-component import edge and BusyBox assignment. `components.tsv`,
`cross-imports.tsv`, `unresolved-imports.tsv`, `shared-types.tsv` and
`busybox.tsv` are generated views. Cross-component binding requires
a matching BTF function prototype; unresolved edges are kept separate.
BTF field types include callback signatures and enum values in layout hashes;
parameter names do not affect a callable type.
Inline child struct layouts contribute to their container's version;
pointers to named types retain separate pointee versions.

Exact IR writes are candidate ownership evidence. A single source file,
table-slot overlap or BTF type match does not prove exclusive ownership,
lifetime, synchronization, or safe replacement. Ambiguous types remain
explicitly shared. No compiled execution is claimed by this inventory.

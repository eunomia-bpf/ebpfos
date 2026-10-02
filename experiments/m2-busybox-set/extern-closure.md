# Function addresses in linked IR globals

The clean pinned `08c459978` BusyBox census has 14 emitted BPF objects that
libbpf cannot load because an external symbol has no kernel BTF record. Five
of these object roots were traced in the 976-function set. Four refer to
function addresses held in linked IR globals: `post_init_entity_util_avg`,
`splice_folio_into_pipe`, `memfd_check_seals_mmap`, and
`xattr_resolve_name` are examples. The linked IR has definitions for targets
such as `enqueue_task_fair`, `page_cache_pipe_buf_confirm`,
`noop_dirty_folio`, and `bad_inode_lookup`; the ordinary splitter leaves
those initializer references as declarations. The fifth traced root directly
calls the x86 module-assembly symbol `__SCT__apic_call_send_IPI`. It is a
declaration in the IR, so no same-IR body can be copied for it.

An isolated trial made the splitter recursively include every defined
function referenced by reachable global initializers. This preserved the
source and verifier rules but was counterproductive:

| Selected root | Ordinary definitions | Expanded definitions | Expanded outcome |
| --- | ---: | ---: | --- |
| `native_send_call_func_single_ipi` | 1 | 1 | BPF; same missing BTF symbol |
| `assign_work` | 0 (unselected) | 3 | inline assembly stop |
| `post_init_entity_util_avg` | 6 | 11,183 | inline assembly stop |
| `splice_folio_into_pipe` | 2 | 11,189 | inline assembly stop |
| `memfd_check_seals_mmap` | 2 | 11,184 | inline assembly stop |
| `xattr_resolve_name` | 2 | 23 | BPF call ABI stop |

The five roots present in the clean traced set previously emitted BPF;
under the broad expansion only one of those five emitted BPF, and that one
still failed libbpf external BTF resolution in the matching four-vCPU KVM
guest. Global records pull in large callback tables and unrelated call
graphs; a plain transitive closure is not a usable resolution rule. The
trial change was removed. A direct-use audit of the root IR
(`global-ref-use.md`) found three native table-address comparisons and one
table-address store; these require preserving native address identity and
reference semantics. These results do not claim component
execution or verifier admission. Arena compat isolation is not verification.

Raw split manifests, compiler logs, emitted object and KVM guest log:
`results/m2-global-fptr-trial-20261002/`.

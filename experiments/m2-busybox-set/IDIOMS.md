# Kernel idiom census

Current canonical cohort: **1012 functions**, `20261006-2d3e88d9f`; LLVM 18.1.3, original matching linked IR. The C++ pass reads IR and preserves all analyses; it emits no code or authority.

Latest completed KVM oracle: **23 running /1020**, 839 emitted /26 admitted, `5bc8fbaec7119abf94b4d91239f1aa1e0ae0b846`. Its previous-cohort outcomes join **1008/1012** current names; 4 new roots are unmeasured, 12 old roots excluded. This is a name projection across kernel/cohort changes, not a new admission result.

Raw: `results/m2-idiom-reference-families-20261006.tar.gz` (`census.json`, `joined-idioms.json`, `per-function.tsv`, `greedy.json`, recorded KVM outcomes). The interrupted broad round was stopped for the design phase; no fresh composed count is inferred.

## Detection and limits

- Lock acquire/release, IRQ/BH variants, allocation/free, references, RCU and user copies: named API families and LLVM inlined debug scopes. Allocation also uses `allocsize`; pointer-result uses are followed through casts, GEPs, PHIs and selects to stores, returns and call arguments. Sinks are observed flows, not proven ownership transfers.
- Reference families include `refcount_*`, `kref_*`, per-CPU references, `file_ref_*`, page/folio counts, and namespace reference/active-reference helpers. Count reads and initialization also use the idiom. An ordinary atomic counter alone is not classified as a reference; the labels do not infer an acquired reference, success, saturation behavior or lifetime.
- Lists/trees: `list_head`, `hlist_node`, `rb_node` GEP types and API families. Container-of: negative constant GEP offsets, including array retreat candidates. Pointer traversals are struct-field pointer loads inside loops. Macro/type erasure can hide sites; candidates can include unrelated idioms.
- Per-CPU: explicit x86 GS memory operands, per-CPU globals/offset loads and API/debug scopes. RCU pointer loads: volatile pointer loads with read-side API/scope evidence in the same function; a protected region is **not** proven. Exception-table accesses are user-copy candidates and may be kernel probes.
- Tagged pointers: bitwise arithmetic with SSA `ptrtoint` ancestry or on an integer carrier later converted by `inttoptr`. The latter includes a stored tag tested before subtracting it from the same carrier. Select predicates, constants and GEP indexes do not propagate address evidence; integer flags alone are excluded. Integer address/index masking can still be a candidate. Loops: ScalarEvolution has no constant maximum backedge count. A symbolic bound may still exist; a constant bound does not imply verifier admission.
- Kernel-field/global writes: stores, atomics, memory intrinsics and inline-assembly indirect outputs identified by LLVM parsed constraints. Struct GEP destinations and globals are recorded separately; globals include per-CPU storage such as `__preempt_count`. Direct stack objects are excluded. Input-only operands and memory clobbers do not identify a write destination. Unknown/untyped destinations and hidden assembly stores can still be missed. This does not infer write authority.
- Native-call effects: matching-image native symbols; callee own-body memory effects plus immediate named API calls. `may_write` includes calls with unknown effects; this is not a transitive effect or non-sleeping proof. Indirect targets remain explicit.

## Per-idiom function counts

| Idiom | All current roots | Rejected at any build/load stage | Rejected at load |
| --- | ---: | ---: | ---: |
| `native_effect:may_write` | 873 | 865 | 708 |
| `kernel_field_write` | 597 | 592 | 483 |
| `native_effect:lock_release` | 502 | 500 | 417 |
| `native_effect:lock_acquire` | 490 | 488 | 404 |
| `per_cpu` | 460 | 452 | 344 |
| `lock_release` | 274 | 273 | 221 |
| `native_effect:lock_interrupt_state` | 265 | 263 | 213 |
| `loop_no_static_bound` | 264 | 262 | 201 |
| `list_or_tree` | 260 | 258 | 210 |
| `lock_acquire` | 258 | 257 | 209 |
| `kernel_global_write` | 224 | 220 | 154 |
| `native_effect:unknown` | 222 | 221 | 167 |
| `native_effect:free` | 182 | 182 | 146 |
| `pointer_traversal_candidate` | 176 | 175 | 130 |
| `native_effect:allocation` | 145 | 145 | 99 |
| `indirect_call` | 138 | 136 | 97 |
| `reference_count` | 131 | 131 | 109 |
| `container_of_candidate` | 122 | 122 | 94 |
| `lock_interrupt_state` | 100 | 99 | 77 |
| `tagged_pointer_candidate` | 99 | 99 | 70 |
| `rcu` | 97 | 96 | 74 |
| `free` | 93 | 93 | 70 |
| `allocation` | 74 | 74 | 40 |
| `native_effect:read_only` | 67 | 67 | 49 |
| `native_effect:reference_count` | 66 | 66 | 53 |
| `native_effect:rcu` | 61 | 61 | 55 |
| `native_effect:per_cpu` | 60 | 60 | 48 |
| `rcu_pointer_load_candidate` | 51 | 50 | 36 |
| `interrupt_state` | 42 | 42 | 10 |
| `user_copy` | 34 | 34 | 12 |
| `user_copy_candidate` | 33 | 32 | 3 |
| `allocation_escape` | 28 | 28 | 19 |
| `native_effect:user_copy` | 27 | 27 | 16 |
| `native_effect:list_or_tree` | 20 | 20 | 17 |
| `native_effect:no_memory` | 6 | 6 | 2 |

## Agreement with actual first verifier failures

Supported structural association: **339/367 (92.4%)** comparable load rejections. **438** other load diagnoses do not identify a unique measured idiom and are excluded from that denominator. Atomic/store log endings are incomplete diagnostics. Agreement is not proof of the cause or of detector completeness.

Native permission checks require the exact denied callee in the census direct-native-call list. Container offsets require container/list evidence; readonly writes require a field/global/escape/mutating-call site; pointer-integer failures require pointer tagging/container evidence. Other messages remain unclassified. Cohort drift, imported closures and erased source evidence can cause disagreement.

| First verifier failure | Agreement | Disagreement | Unclassified |
| --- | ---: | ---: | ---: |
| `atomic_at_verifier_log_end` | 0 | 0 | 57 |
| `bounds_or_loop` | 3 | 0 | 10 |
| `btf_argument_type_incomplete` | 0 | 0 | 25 |
| `global_argument_type_unsupported` | 0 | 0 | 4 |
| `kernel_call_limit` | 0 | 0 | 17 |
| `koperation_permission` | 0 | 0 | 3 |
| `native_kfunc_permission` | 282 | 8 | 0 |
| `native_readonly_access` | 17 | 0 | 0 |
| `other_verifier_or_interleaved` | 0 | 0 | 42 |
| `pointer_integer_operation` | 10 | 3 | 0 |
| `recursive_bpf_call` | 0 | 0 | 26 |
| `scalar_dereference` | 0 | 0 | 96 |
| `scalar_for_pointer_argument` | 0 | 0 | 33 |
| `store_at_verifier_log_end` | 0 | 0 | 93 |
| `typed_container_offset` | 27 | 17 | 0 |
| `unknown_effect_pointer` | 0 | 0 | 5 |
| `unsupported_call_abi` | 0 | 0 | 27 |

### Disagreements to inspect

All mismatches are retained here. The existing `typed_container_offset` group also includes indexed fields and positive offsets, beyond the negative-offset/list detector. Pointer math can occur in imported callees or use arithmetic without a measured tag/container form. Resolved indirect calls can name native targets absent from this direct-call census. These are measurement limitations to investigate, not evidence that a verifier design already handles them.

| First failure | Current roots without matching evidence |
| --- | --- |
| `native_kfunc_permission` | `alloc_inode`, `atime_needs_update`, `d_same_name`, `inode_update_time`, `remove_vma`, `shmem_file_read_iter`, `special_mapping_fault`, `wakeup_preempt` |
| `pointer_integer_operation` | `__uart_start`, `inode_wait_for_writeback`, `simple_offset_add` |
| `typed_container_offset` | `__legitimize_mnt`, `do_dec_rlimit_put_ucounts`, `get_old_pud`, `get_pid_task`, `inc_rlimit_get_ucounts`, `invoke_rcu_core`, `mnt_get_write_access`, `mnt_put_write_access`, `pid_child_should_wake`, `put_pid`, `sched_balance_trigger`, `set_task_cpu`, `set_task_max_allowed_capacity`, `set_tracefs_inode_owner`, `splice_folio_into_pipe`, `tracefs_setattr`, `ttwu_queue_wakelist` |

## Greedy design coverage

Eligible: **792** current-name roots with a recorded load rejection and at least one observed idiom. Compilation barriers and unmeasured roots are excluded. Each function requires its entire observed candidate set; no universally handled set is inferred from admitted examples.

Conditional model: **handle idiom set S → N more functions have every recorded candidate idiom handled**. S is the cumulative union of the added idioms through that row. This ranks coverage, **not predicted passes**: missing idioms, authority, signature constraints and other verifier obligations can still block a function. Bundles maximize additional covered functions per added idiom (unit design cost); a real design may cost more. The raw greedy table retains each newly covered function.

| Round | Added idiom set | More functions | Cumulative covered | Covered with first-failure support |
| --- | --- | ---: | ---: | ---: |
| 1 | `kernel_field_write`, `native_effect:may_write` | 63 | 63 | 28 |
| 2 | `per_cpu` | 25 | 88 | 33 |
| 3 | `container_of_candidate`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:rcu`, `native_effect:reference_count`, `native_effect:unknown`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` | 357 | 445 | 184 |
| 4 | `indirect_call` | 61 | 506 | 200 |
| 5 | `free`, `tagged_pointer_candidate` | 84 | 590 | 233 |
| 6 | `native_effect:read_only` | 39 | 629 | 254 |
| 7 | `native_effect:allocation`, `native_effect:per_cpu` | 73 | 702 | 291 |
| 8 | `allocation`, `allocation_escape` | 38 | 740 | 317 |
| 9 | `native_effect:list_or_tree` | 16 | 756 | 321 |
| 10 | `native_effect:user_copy`, `user_copy` | 21 | 777 | 331 |
| 11 | `interrupt_state` | 10 | 787 | 338 |
| 12 | `user_copy_candidate` | 3 | 790 | 339 |
| 13 | `native_effect:no_memory` | 2 | 792 | 339 |

## Allocation result locations

Direct allocator-call SSA flows are listed below; debug-scope-only inlined allocator detections have no recoverable allocator-result SSA value in this report. Sinks name the accessed struct and index path, stack storage, global, return, or receiving call. They do not establish lifetime or transfer of ownership. An empty sink list means no observed sink, not a proven lack of escape.

| Function | Allocator | Observed result sinks |
| --- | --- | --- |
| `__alloc_frozen_pages_noprof` | `__alloc_pages_slowpath` | `call:__do_trace_mm_page_alloc`, `return` |
| `__anon_vma_prepare` | `kmem_cache_alloc_noprof` | `call:anon_vma_interval_tree_insert`, `call:kmem_cache_free`, `field:struct.list_head[0,1]`, `field:struct.vm_area_struct[0,5]` |
| `__anon_vma_prepare` | `kmem_cache_alloc_noprof` | `call:__put_anon_vma`, `call:anon_vma_interval_tree_insert`, `call:down_write`, `call:indirect`, `field:struct.anon_vma[0,5]`, `field:struct.anon_vma_chain[0,1]`, `field:struct.vm_area_struct[0,6]`, `unresolved_memory` |
| `__d_alloc` | `kmem_cache_alloc_lru_noprof` | `call:indirect`, `call:kmem_cache_free`, `call:llvm.memcpy.p0.p0.i64`, `call:llvm.memset.p0.i64`, `field:struct.dentry[0,12,0,1]`, `field:struct.dentry[0,12]`, `field:struct.dentry[0,3]`, `field:struct.dentry[0,4,0,1]`, `return` |
| `__d_alloc` | `__kmalloc_noprof` | `call:llvm.memcpy.p0.p0.i64`, `field:struct.dentry[0,4,0,1]` |
| `__get_vm_area_node` | `__kmalloc_cache_node_noprof` | `call:alloc_vmap_area`, `call:kfree`, `return` |
| `__kmalloc_node_noprof` | `__kmalloc_large_node_noprof` | `call:__do_trace_kmalloc`, `return` |
| `__kmalloc_node_track_caller_noprof` | `__kmalloc_large_node_noprof` | `call:__do_trace_kmalloc`, `return` |
| `__kmalloc_noprof` | `__kmalloc_large_node_noprof` | `call:__do_trace_kmalloc`, `return` |
| `__kvmalloc_node_noprof` | `__kmalloc_large_node_noprof` | `call:__do_trace_kmalloc`, `return` |
| `__kvmalloc_node_noprof` | `__vmalloc_node_range_noprof` | `return` |
| `__pmd_alloc` | `__alloc_frozen_pages_noprof` | `call:indirect` |
| `__pud_alloc` | `__alloc_frozen_pages_noprof` | `call:indirect` |
| `__send_signal_locked` | `kmem_cache_alloc_noprof` | `call:llvm.memcpy.p0.p0.i64`, `call:llvm.memset.p0.i64`, `field:struct.list_head[0,1]`, `unresolved_memory` |
| `__vmalloc_node_noprof` | `__vmalloc_node_range_noprof` | `return` |
| `__vmalloc_node_range_noprof` | `__vmalloc_node_noprof` | `call:alloc_pages_bulk_noprof`, `field:struct.vm_struct[0,4]` |
| `__vmalloc_node_range_noprof` | `__kmalloc_node_noprof` | `call:alloc_pages_bulk_noprof`, `field:struct.vm_struct[0,4]` |
| `__vmalloc_node_range_noprof` | `__alloc_frozen_pages_noprof` | `unresolved_memory` |
| `__vmalloc_node_range_noprof` | `alloc_pages_bulk_noprof` | None detected |
| `__vmalloc_node_range_noprof` | `__alloc_frozen_pages_noprof` | `unresolved_memory` |
| `__x64_sys_mount` | `__kmalloc_cache_noprof` | `call:_copy_from_user`, `call:do_mount`, `call:kfree`, `return` |
| `alloc_bprm` | `__kmalloc_cache_noprof` | `call:create_init_stack_vma`, `call:free_bprm`, `call:llvm.memcpy.p0.p0.i64`, `return` |
| `alloc_empty_file` | `kmem_cache_alloc_noprof` | `call:init_file`, `return` |
| `alloc_fs_context` | `__kmalloc_cache_noprof` | `call:indirect`, `call:put_fs_context`, `return` |
| `alloc_inode` | `kmem_cache_alloc_lru_noprof` | `call:inode_init_always_gfp`, `return` |
| `alloc_pid` | `kmem_cache_alloc_noprof` | `call:free_pid`, `call:idr_replace`, `call:kmem_cache_free`, `call:llvm.memset.p0.i64`, `call:pidfs_add_pid`, `field:struct.pid[0,6,1,1]`, `field:struct.pid[0,6,1]`, `return` |
| `alloc_pipe_info` | `__kmalloc_cache_noprof` | `call:kfree`, `field:struct.pipe_inode_info[0,1,1,1]`, `field:struct.pipe_inode_info[0,1,1]`, `field:struct.pipe_inode_info[0,2,1,1]`, `field:struct.pipe_inode_info[0,2,1]`, `return` |
| `alloc_pipe_info` | `__kmalloc_noprof` | `field:struct.pipe_inode_info[0,16]` |
| `alloc_vfsmnt` | `kmem_cache_alloc_noprof` | `call:__xa_alloc`, `call:kmem_cache_free`, `call:llvm.memset.p0.i64`, `field:struct.mount[0,11,1]`, `field:struct.mount[0,11]`, `field:struct.mount[0,12,1]`, `field:struct.mount[0,12]`, `field:struct.mount[0,13,1]`, `field:struct.mount[0,13]`, `field:struct.mount[0,4]`, `field:struct.mount[0,6,1]`, `field:struct.mount[0,6]`, `field:struct.mount[0,7,1]`, `field:struct.mount[0,7]`, `return` |
| `alloc_vfsmnt` | `pcpu_alloc_noprof` | `call:indirect`, `field:struct.mount[0,5]` |
| `alloc_vmap_area` | `kmem_cache_alloc_node_noprof` | `call:insert_vmap_area`, `call:kmem_cache_free`, `return` |
| `anon_pipe_write` | `__alloc_frozen_pages_noprof` | `call:anon_pipe_put_page`, `call:copy_page_from_iter`, `field:struct.pipe_buffer[*]` |
| `anon_vma_clone` | `kmem_cache_alloc_noprof` | `field:struct.list_head[0,1]`, `field:struct.vm_area_struct[0,5]` |
| `anon_vma_fork` | `kmem_cache_alloc_noprof` | `call:__put_anon_vma`, `call:anon_vma_interval_tree_insert`, `call:indirect`, `call:llvm.memset.p0.i64`, `field:struct.anon_vma[0,5]`, `field:struct.anon_vma_chain[0,1]`, `field:struct.vm_area_struct[0,6]`, `unresolved_memory` |
| `anon_vma_fork` | `kmem_cache_alloc_noprof` | `call:anon_vma_interval_tree_insert`, `call:kmem_cache_free`, `field:struct.list_head[0,1]`, `field:struct.vm_area_struct[0,5]` |
| `copy_fs_struct` | `kmem_cache_alloc_noprof` | `call:llvm.memcpy.p0.p0.i64`, `call:path_get`, `return` |
| `copy_mm` | `kmem_cache_alloc_noprof` | `call:__mmput`, `call:dup_mmap`, `call:indirect`, `call:llvm.memcpy.p0.p0.i64`, `call:mm_init`, `field:struct.task_struct[0,48]`, `field:struct.task_struct[0,49]` |
| `copy_page_range` | `__alloc_frozen_pages_noprof` | `call:__folio_put`, `call:folio_add_lru_vma`, `call:folio_add_new_anon_rmap`, `call:indirect` |
| `copy_sighand` | `kmem_cache_alloc_noprof` | `call:llvm.memcpy.p0.p0.i64`, `field:struct.task_struct[0,97]` |
| `copy_signal` | `kmem_cache_alloc_noprof` | `call:llvm.memcpy.p0.p0.i64`, `call:llvm.memset.p0.i64`, `field:struct.signal_struct[0,5,1,1]`, `field:struct.signal_struct[0,5,1]`, `field:struct.signal_struct[0,7,0,1]`, `field:struct.signal_struct[0,7]`, `field:struct.task_struct[0,72,1]`, `field:struct.task_struct[0,72]`, `field:struct.task_struct[0,96]` |
| `do_getname` | `kmem_cache_alloc_noprof` | `call:getname_long`, `call:kmem_cache_free`, `call:strncpy_from_user`, `return`, `unresolved_memory` |
| `dup_fd` | `kmem_cache_alloc_noprof` | `call:__free_fdtable`, `call:kmem_cache_free`, `field:struct.files_struct[0,2,1,1]`, `field:struct.files_struct[0,2,1]`, `field:struct.files_struct[0,3]`, `field:struct.files_struct[0,4,1]`, `field:struct.files_struct[0,4,2]`, `field:struct.files_struct[0,4,3]`, `field:struct.files_struct[0,4,4]`, `return` |
| `dup_task_struct` | `kmem_cache_alloc_node_noprof` | `call:dup_user_cpus_ptr`, `call:indirect`, `call:kmem_cache_free`, `call:llvm.memcpy.p0.p0.i64`, `call:llvm.memset.p0.i64`, `field:struct.task_struct[0,29]`, `return` |
| `dup_task_struct` | `__vmalloc_node_noprof` | `call:find_vmap_area`, `field:struct.task_struct[0,3]` |
| `dup_user_cpus_ptr` | `__kmalloc_cache_node_noprof` | `call:kfree`, `field:struct.task_struct[0,30]` |
| `file_tty_write` | `__kvmalloc_node_noprof` | `field:struct.tty_struct[0,34]` |
| `free_percpu` | `vmalloc_to_page` | None detected |
| `get_free_pages_noprof` | `__alloc_frozen_pages_noprof` | None detected |
| `get_mountpoint` | `__kmalloc_cache_noprof` | `call:kfree`, `field:struct.list_head[0,1]`, `field:struct.syscore[0,1]`, `field:union.anon.58[*]` |
| `handle_mm_fault` | `__alloc_frozen_pages_noprof` | `call:__folio_put`, `call:indirect`, `call:map_anon_folio_pte_pf` |
| `handle_mm_fault` | `__alloc_frozen_pages_noprof` | `call:__folio_put`, `call:indirect`, `stack` |
| `handle_mm_fault` | `__alloc_frozen_pages_noprof` | `call:__folio_put`, `call:folio_add_lru_vma`, `call:folio_add_new_anon_rmap`, `call:indirect` |
| `iter_file_splice_write` | `__kmalloc_noprof` | `call:kfree`, `stack` |
| `iter_file_splice_write` | `__kmalloc_noprof` | `call:kfree`, `stack` |
| `kmem_cache_prefill_sheaf` | `__kmalloc_noprof` | `call:__kmem_cache_alloc_bulk`, `call:kfree`, `return` |
| `kmem_cache_prefill_sheaf` | `__kmem_cache_alloc_bulk` | None detected |
| `kmem_cache_prefill_sheaf` | `__kmalloc_noprof` | `call:__kmem_cache_free_bulk`, `call:__prefill_sheaf_pfmemalloc`, `call:kfree`, `return` |
| `kstrdup` | `__kmalloc_node_track_caller_noprof` | `call:llvm.memcpy.p0.p0.i64`, `return` |
| `load_elf_binary` | `__kmalloc_noprof` | `call:kernel_read`, `call:kfree`, `call:open_exec` |
| `load_elf_binary` | `__kmalloc_cache_noprof` | `call:kernel_read`, `call:kfree`, `call:load_elf_interp`, `call:load_elf_phdrs` |
| `load_elf_phdrs` | `__kmalloc_noprof` | `call:kernel_read`, `call:kfree`, `return` |
| `memdup_user` | `__kmalloc_node_track_caller_noprof` | `call:_copy_from_user`, `call:kfree`, `return` |
| `mm_alloc` | `kmem_cache_alloc_noprof` | `call:llvm.memset.p0.i64`, `call:mm_init` |
| `new_slab` | `kmalloc_fix_flags` | None detected |
| `new_slab` | `alloc_frozen_pages_nolock_noprof` | `call:indirect`, `return` |
| `new_slab` | `__alloc_frozen_pages_noprof` | `call:indirect`, `return` |
| `new_slab` | `alloc_frozen_pages_nolock_noprof` | `call:indirect`, `return` |
| `new_slab` | `__alloc_frozen_pages_noprof` | `call:indirect`, `return` |
| `perf_event_mmap` | `__kmalloc_cache_noprof` | `call:d_path`, `call:kfree` |
| `pgd_alloc` | `__alloc_frozen_pages_noprof` | `call:indirect` |
| `prepare_creds` | `kmem_cache_alloc_noprof` | `call:abort_creds`, `call:llvm.memcpy.p0.p0.i64`, `return` |
| `proc_alloc_inode` | `kmem_cache_alloc_lru_noprof` | `call:llvm.memset.p0.i64`, `return` |
| `proc_pid_readlink` | `__kmalloc_cache_noprof` | `call:d_path`, `call:kfree` |
| `proc_self_get_link` | `__kmalloc_cache_noprof` | `call:sprintf`, `field:struct.list_head[0,1]`, `return` |
| `pte_alloc_one` | `__alloc_frozen_pages_noprof` | `return` |
| `shmem_alloc_inode` | `kmem_cache_alloc_lru_noprof` | `return` |
| `shmem_get_folio_gfp` | `__alloc_frozen_pages_noprof` | `argument_memory`, `call:__folio_batch_add_and_move`, `call:__folio_put`, `call:filemap_remove_folio`, `call:folio_wake_bit`, `call:indirect`, `call:shmem_add_to_page_cache`, `return` |
| `shmem_init_fs_context` | `__kmalloc_cache_noprof` | `field:struct.fs_context[0,3]` |
| `shmem_symlink` | `__kmalloc_node_track_caller_noprof` | `call:llvm.memcpy.p0.p0.i64`, `field:struct.inode[0,43]` |
| `slab_alloc_node` | `___slab_alloc` | `call:llvm.memset.p0.i64`, `return` |
| `strndup_user` | `memdup_user` | `return` |
| `trackpoint_detect` | `__kmalloc_cache_noprof` | `argument_memory` |
| `unshare_sighand` | `kmem_cache_alloc_noprof` | `call:llvm.memcpy.p0.p0.i64`, `field:struct.task_struct[0,97]` |
| `uprobe_copy_process` | `__kmalloc_node_track_caller_noprof` | `call:kfree`, `call:llvm.memcpy.p0.p0.i64`, `unresolved_memory` |
| `uprobe_copy_process` | `__kmalloc_node_track_caller_noprof` | `call:llvm.memcpy.p0.p0.i64`, `field:struct.return_instance[0,9]` |
| `va_alloc` | `kmem_cache_alloc_noprof` | `call:insert_vmap_area_augment` |
| `vfs_parse_fs_qstr` | `__kmalloc_node_track_caller_noprof` | `call:llvm.memcpy.p0.p0.i64`, `stack` |
| `vm_area_alloc` | `kmem_cache_alloc_noprof` | `call:llvm.memset.p0.i64`, `field:struct.vm_area_struct[0,5,1]`, `field:struct.vm_area_struct[0,5]`, `return` |
| `vm_area_dup` | `kmem_cache_alloc_noprof` | `call:kmem_cache_free`, `call:llvm.memcpy.p0.p0.i64`, `field:struct.vm_area_struct[0,5,1]`, `field:struct.vm_area_struct[0,5]`, `return` |

## Per-function idiom sets: rejected roots

Every joined root rejected before workload is listed below. `joined-idioms.json` retains instruction sites, source locations, native callees/effects, allocation sinks and loop SCEVs. Workload-only unexercised roots are not verifier rejections.

| Function | First stage / failure | Observed idiom set |
| --- | --- | --- |
| `____fput` | load/native_kfunc_permission | `container_of_candidate`, `native_effect:free`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown` |
| `___d_drop` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `per_cpu`, `tagged_pointer_candidate` |
| `___free_pages` | load/atomic_at_verifier_log_end | `free`, `kernel_field_write`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `___slab_alloc` | entry/native_argument_count | `allocation`, `container_of_candidate`, `interrupt_state`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `___task_rq_lock` | load/other_verifier_or_interleaved | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__alloc_frozen_pages_noprof` | load/native_readonly_access | `allocation`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `reference_count` |
| `__anon_vma_interval_tree_augment_rotate` | load/typed_container_offset | `container_of_candidate` |
| `__anon_vma_prepare` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `__cleanup_sighand` | load/atomic_at_verifier_log_end | `free`, `kernel_field_write`, `native_effect:free`, `native_effect:may_write`, `reference_count` |
| `__common_interrupt` | extract/unavailable_native_import | `indirect_call`, `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `__d_alloc` | codegen/<inline asm>:1:2: error: invalid register/token name | `allocation`, `allocation_escape`, `container_of_candidate`, `free`, `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `__d_free` | load/native_kfunc_permission | `container_of_candidate`, `free`, `native_effect:free`, `native_effect:may_write` |
| `__d_instantiate` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:may_write`, `per_cpu` |
| `__d_lookup` | load/scalar_dereference | `container_of_candidate`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `tagged_pointer_candidate` |
| `__d_lookup_rcu` | load/native_kfunc_permission | `container_of_candidate`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `tagged_pointer_candidate`, `user_copy_candidate` |
| `__d_lookup_unhash` | load/pointer_integer_operation | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `per_cpu`, `tagged_pointer_candidate` |
| `__d_rehash` | load/bounds_or_loop | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `per_cpu`, `tagged_pointer_candidate` |
| `__default_send_IPI_dest_field` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:may_write` |
| `__dentry_kill` | load/store_at_verifier_log_end | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:unknown`, `per_cpu`, `reference_count` |
| `__dequeue_entity` | load/bounds_or_loop | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `__dequeue_signal` | entry/native_parameter_type | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write` |
| `__do_fault` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `__do_pipe_flags` | load/scalar_for_pointer_argument | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu` |
| `__do_wait` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `pointer_traversal_candidate` |
| `__enqueue_entity` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `__file_ref_put` | load/atomic_at_verifier_log_end | `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `__filename_parentat` | load/other_verifier_or_interleaved | `kernel_field_write`, `list_or_tree`, `native_effect:free`, `native_effect:may_write`, `per_cpu` |
| `__flush_smp_call_function_queue` | load/unsupported_call_abi | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `__folio_batch_add_and_move` | lower/opt: /workspaces/repository/.build/r-current-round/unified/units/units/11181.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `reference_count` |
| `__follow_mount_rcu` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `__fput` | load/other_verifier_or_interleaved | `container_of_candidate`, `free`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `native_effect:unknown`, `per_cpu` |
| `__fput_deferred` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `__free_frozen_pages` | load/native_kfunc_permission | `free`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `reference_count`, `tagged_pointer_candidate` |
| `__free_slab` | entry/native_btf_function_count_0 | `kernel_field_write`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__fs_parse` | load/unsupported_call_abi | `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `native_effect:read_only`, `pointer_traversal_candidate` |
| `__get_file_rcu` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `__get_pfnblock_flags_mask` | entry/native_btf_function_count_0 | `reference_count` |
| `__get_unmapped_area` | load/scalar_dereference | `indirect_call`, `native_effect:may_write`, `per_cpu` |
| `__get_user_pages` | load/native_kfunc_permission | `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `tagged_pointer_candidate`, `user_copy` |
| `__get_vm_area_node` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_irq_matrix_offline void (ptr, ptr, ptr): Looks like the | `allocation`, `free`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__handle_irq_event_percpu` | codegen/<inline asm>:1:2: error: invalid register/token name | `indirect_call`, `interrupt_state`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `__hrtimer_get_next_event` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `__hrtimer_run_queues` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/pid.c:0:0: in function __SCT__tp_func_thermal_temperature void (ptr, ptr, ptr): Looks like the BPF | `indirect_call`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `__hrtimer_setup` | load/btf_argument_type_incomplete | `kernel_field_write`, `list_or_tree`, `per_cpu` |
| `__i8042_command` | load/unsupported_call_abi | `native_effect:may_write`, `native_effect:unknown` |
| `__kernel_read` | load/native_kfunc_permission | `indirect_call`, `native_effect:may_write`, `per_cpu` |
| `__kmalloc_cache_node_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `__kmalloc_cache_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `__kmalloc_node_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `__kmalloc_node_track_caller_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `__kmalloc_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `__kmem_cache_free_bulk` | load/scalar_for_pointer_argument | `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `__kvmalloc_node_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `__legitimize_mnt` | load/typed_container_offset | `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__legitimize_path` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `__local_bh_enable_ip` | codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2158891765 | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `__lookup_mnt` | load/pointer_integer_operation | `loop_no_static_bound`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `__lookup_slow` | load/recursive_bpf_call | `indirect_call`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `__mark_inode_dirty` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `__mmap_complete` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `per_cpu` |
| `__mmdrop` | codegen/error: kernel-src/kernel/fork.c:635:4: in function __mmdrop void (ptr, ptr): 0x5982535e0790: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/kernel/fork.c:635:4 @[ kernel-s | `free`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `__mod_zone_page_state` | load/other_verifier_or_interleaved | `kernel_field_write`, `kernel_global_write`, `per_cpu` |
| `__note_gp_changes` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `__ns_ref_active_get` | load/atomic_at_verifier_log_end | `indirect_call`, `kernel_field_write`, `loop_no_static_bound`, `pointer_traversal_candidate`, `reference_count` |
| `__ns_ref_active_put` | load/atomic_at_verifier_log_end | `indirect_call`, `kernel_field_write`, `loop_no_static_bound`, `pointer_traversal_candidate`, `reference_count` |
| `__page_cache_release` | load/scalar_dereference | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu` |
| `__pmd_alloc` | load/native_kfunc_permission | `allocation`, `free`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count`, `tagged_pointer_candidate` |
| `__ps2_command` | load/scalar_for_pointer_argument | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `__pte_alloc` | load/native_kfunc_permission | `free`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `__pte_offset_map` | load/store_at_verifier_log_end | `kernel_global_write`, `native_effect:may_write`, `per_cpu`, `rcu`, `tagged_pointer_candidate` |
| `__ptrace_may_access` | load/scalar_dereference | `kernel_global_write`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `__pud_alloc` | load/native_kfunc_permission | `allocation`, `free`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count`, `tagged_pointer_candidate` |
| `__put_anon_vma` | load/native_kfunc_permission | `free`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `__put_cred` | load/scalar_dereference | `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `rcu` |
| `__put_unused_fd` | load/native_readonly_access | `kernel_field_write` |
| `__remove_hrtimer` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:may_write` |
| `__remove_shared_vm_struct` | load/atomic_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `__resched_curr` | load/recursive_bpf_call | `indirect_call`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu` |
| `__sched_balance_update_blocked_averages` | load/native_kfunc_permission | `indirect_call`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__sched_fork` | entry/native_btf_function_count_0 | `kernel_field_write`, `list_or_tree`, `native_effect:may_write` |
| `__send_signal_locked` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `__set_current_blocked` | load/scalar_dereference | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__set_task_blocked` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `per_cpu` |
| `__set_task_comm` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only` |
| `__sigqueue_free` | load/native_kfunc_permission | `free`, `kernel_field_write`, `native_effect:free`, `native_effect:may_write` |
| `__smp_call_single_queue` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `__split_vma` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `__start_dirop` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `__sysvec_apic_timer_interrupt` | extract/unavailable_native_import | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `__sysvec_call_function_single` | extract/unavailable_native_import | `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `__task_pid_nr_ns` | load/scalar_dereference | `kernel_global_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `__timekeeping_advance` | entry/native_btf_function_count_0 | `indirect_call`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write` |
| `__tlb_gather_mmu` | entry/native_argument_count | `kernel_field_write`, `per_cpu` |
| `__tlb_remove_folio_pages_size` | entry/native_argument_count | `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `__traverse_mounts` | load/recursive_bpf_call | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate`, `reference_count` |
| `__try_to_del_timer_sync` | load/native_kfunc_permission | `kernel_field_write`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `__uart_start` | load/pointer_integer_operation | `indirect_call` |
| `__unlock_mount` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu` |
| `__update_load_avg_blocked_se` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `__update_load_avg_cfs_rq` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/sched/build_policy.c:0:0: in function __SCT__tp_func_pelt_se_tp void (ptr, ptr, ptr): Looks like t | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only` |
| `__update_load_avg_se` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only` |
| `__vfs_getxattr` | load/native_kfunc_permission | `indirect_call`, `native_effect:may_write`, `native_effect:read_only` |
| `__vm_enough_memory` | load/unsupported_call_abi | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `__vm_munmap` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__vma_link_file` | load/atomic_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `__vma_start_exclude_readers` | load/atomic_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `__vma_start_write` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write`, `reference_count` |
| `__vmalloc_node_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `__vmalloc_node_range_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `allocation_escape`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `pointer_traversal_candidate`, `reference_count` |
| `__vmap_pages_range_noflush` | load/global_argument_type_unsupported | `kernel_global_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `tagged_pointer_candidate` |
| `__vmf_anon_prepare` | load/native_kfunc_permission | `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `__wake_up_bit` | load/scalar_for_pointer_argument | `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `__wake_up_common` | load/recursive_bpf_call | `container_of_candidate`, `indirect_call`, `list_or_tree`, `loop_no_static_bound` |
| `__wake_up_common_lock` | load/btf_argument_type_incomplete | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `__x64_sys_arch_prctl` | load/scalar_dereference | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `__x64_sys_brk` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `__x64_sys_clone` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu` |
| `__x64_sys_close` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu` |
| `__x64_sys_dup2` | load/scalar_dereference | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `rcu` |
| `__x64_sys_execve` | load/native_kfunc_permission | `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:user_copy` |
| `__x64_sys_exit_group` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `__x64_sys_fcntl` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:no_memory`, `native_effect:read_only`, `native_effect:reference_count`, `native_effect:user_copy`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `tagged_pointer_candidate`, `user_copy`, `user_copy_candidate` |
| `__x64_sys_getppid` | entry/native_btf_function_count_0 | `kernel_global_write`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `__x64_sys_getrandom` | load/native_kfunc_permission | `native_effect:may_write` |
| `__x64_sys_mmap` | codegen/error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array  | `native_effect:may_write` |
| `__x64_sys_mount` | load/native_kfunc_permission | `allocation`, `free`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:user_copy`, `tagged_pointer_candidate`, `user_copy` |
| `__x64_sys_newfstatat` | load/native_kfunc_permission | `native_effect:may_write` |
| `__x64_sys_newuname` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `user_copy`, `user_copy_candidate` |
| `__x64_sys_openat` | load/native_kfunc_permission | `native_effect:may_write` |
| `__x64_sys_prctl` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:no_memory`, `native_effect:unknown`, `native_effect:user_copy`, `per_cpu`, `tagged_pointer_candidate`, `user_copy`, `user_copy_candidate` |
| `__x64_sys_prlimit64` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:user_copy`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count`, `user_copy`, `user_copy_candidate` |
| `__x64_sys_rt_sigaction` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy`, `user_copy`, `user_copy_candidate` |
| `__x64_sys_rt_sigreturn` | entry/native_btf_function_count_0 | `container_of_candidate`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy`, `per_cpu`, `tagged_pointer_candidate`, `user_copy` |
| `__x64_sys_sendfile64` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:user_copy`, `tagged_pointer_candidate`, `user_copy` |
| `__x64_sys_symlink` | load/native_kfunc_permission | `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown`, `native_effect:user_copy` |
| `__x64_sys_wait4` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `native_effect:may_write`, `user_copy`, `user_copy_candidate` |
| `__zap_vma_range` | load/unsupported_call_abi | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `tagged_pointer_candidate` |
| `__zone_watermark_ok` | load/bounds_or_loop | `list_or_tree`, `pointer_traversal_candidate` |
| `_get_random_bytes` | load/btf_argument_type_incomplete | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `_install_special_mapping` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown` |
| `_raw_read_lock` | load/atomic_at_verifier_log_end | `kernel_global_write`, `lock_acquire`, `native_effect:lock_acquire`, `native_effect:may_write`, `per_cpu` |
| `_raw_read_unlock` | load/atomic_at_verifier_log_end | `kernel_global_write`, `lock_release`, `per_cpu` |
| `_raw_spin_lock` | load/atomic_at_verifier_log_end | `kernel_global_write`, `lock_acquire`, `native_effect:lock_acquire`, `native_effect:may_write`, `per_cpu` |
| `_raw_spin_lock_irq` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `native_effect:lock_acquire`, `native_effect:may_write`, `per_cpu` |
| `_raw_spin_lock_irqsave` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `native_effect:lock_acquire`, `native_effect:may_write`, `per_cpu` |
| `_raw_spin_trylock` | load/atomic_at_verifier_log_end | `kernel_global_write`, `lock_acquire`, `per_cpu` |
| `_raw_spin_unlock` | load/store_at_verifier_log_end | `kernel_global_write`, `lock_release`, `per_cpu` |
| `_raw_spin_unlock_irq` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_global_write`, `lock_interrupt_state`, `lock_release`, `per_cpu` |
| `_raw_spin_unlock_irqrestore` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_global_write`, `lock_interrupt_state`, `lock_release`, `per_cpu` |
| `_raw_write_lock_irq` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `native_effect:lock_acquire`, `native_effect:may_write`, `per_cpu` |
| `_raw_write_unlock_irq` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_global_write`, `lock_interrupt_state`, `lock_release`, `per_cpu` |
| `account_process_tick` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `account_system_time` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `acct_arg_size` | load/scalar_dereference | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `activate_task` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `native_effect:may_write` |
| `add_device_randomness` | load/btf_argument_type_incomplete | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `add_interrupt_randomness` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate` |
| `add_wait_queue` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `alloc_bprm` | load/unsupported_call_abi | `allocation`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `per_cpu` |
| `alloc_empty_file` | load/unsupported_call_abi | `allocation`, `kernel_global_write`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `alloc_fd` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:read_only`, `per_cpu`, `pointer_traversal_candidate` |
| `alloc_file` | load/scalar_dereference | `native_effect:allocation`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `alloc_file_clone` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `alloc_file_pseudo` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `per_cpu` |
| `alloc_from_pcs` | entry/native_argument_count | `kernel_field_write`, `kernel_global_write`, `per_cpu` |
| `alloc_fs_context` | load/native_kfunc_permission | `allocation`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `reference_count` |
| `alloc_inode` | load/native_kfunc_permission | `allocation`, `indirect_call`, `native_effect:allocation`, `native_effect:may_write` |
| `alloc_new_pud` | load/other_verifier_or_interleaved | `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `alloc_pid` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `container_of_candidate`, `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `reference_count` |
| `alloc_pipe_info` | load/scalar_dereference | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `reference_count` |
| `alloc_vfsmnt` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `alloc_vmap_area` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_notifier_register void (ptr, ptr, ptr): Looks like the  | `allocation`, `container_of_candidate`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `anon_pipe_buf_release` | load/native_kfunc_permission | `native_effect:may_write` |
| `anon_pipe_put_page` | load/pointer_integer_operation | `free`, `kernel_field_write`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count`, `tagged_pointer_candidate` |
| `anon_pipe_read` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/cpu/proc.c:0:0: in function __SCT__tp_func_pelt_dl_tp void (ptr, ptr, ptr): Looks like th | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `anon_pipe_write` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_pelt_cfs_tp void (ptr, ptr, ptr): Looks like the BPF st | `allocation`, `allocation_escape`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `pointer_traversal_candidate`, `reference_count` |
| `anon_vma_clone` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `container_of_candidate`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `anon_vma_fork` | load/store_at_verifier_log_end | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `anon_vma_interval_tree_insert` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown` |
| `anon_vma_interval_tree_remove` | load/bounds_or_loop | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `apic_ack_edge` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `apic_ack_irq` | extract/unavailable_native_import | `native_effect:may_write`, `native_effect:unknown` |
| `arch_align_stack` | load/scalar_dereference | `native_effect:may_write`, `per_cpu` |
| `arch_do_signal_or_restart` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `arch_get_unmapped_area_topdown` | load/scalar_dereference | `native_effect:may_write`, `per_cpu` |
| `arch_pick_mmap_layout` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `arch_setup_new_exec` | load/scalar_dereference | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `arch_uprobe_clear_state` | load/native_readonly_access | `free`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `atime_needs_update` | load/native_kfunc_permission | `native_effect:may_write` |
| `attach_entity_load_avg` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/sched/fair.c:0:0: in function __SCT__tp_func_sched_kthread_stop void (ptr, ptr, ptr): Looks like t | `indirect_call`, `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `attach_recursive_mnt` | load/scalar_dereference | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `per_cpu`, `pointer_traversal_candidate` |
| `autoremove_wake_function` | load/btf_argument_type_incomplete | `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `avg_vruntime` | load/store_at_verifier_log_end | `kernel_field_write` |
| `begin_new_exec` | load/typed_container_offset | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:read_only`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `blake2s_compress` | extract/unavailable_native_import | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown` |
| `blake2s_update` | load/scalar_for_pointer_argument | `kernel_field_write`, `native_effect:may_write` |
| `bprm_execve` | codegen/<inline asm>:1:2: error: invalid register/token name | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `bprm_stack_limits` | load/store_at_verifier_log_end | `kernel_field_write` |
| `calc_global_load` | load/native_readonly_access | `kernel_global_write` |
| `calc_global_load_tick` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write` |
| `calc_wheel_index` | load/scalar_for_pointer_argument | None detected |
| `calculate_sigpending` | load/scalar_dereference | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `call_function_single_prep_ipi` | load/atomic_at_verifier_log_end | `loop_no_static_bound`, `native_effect:may_write`, `per_cpu` |
| `call_proc_get_link` | load/recursive_bpf_call | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu`, `reference_count` |
| `call_rcu` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu` |
| `cap_bprm_creds_from_file` | load/unsupported_call_abi | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:may_write`, `native_effect:read_only`, `per_cpu` |
| `cap_capable` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `cap_mmap_addr` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `cap_task_prctl` | load/scalar_dereference | `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write`, `per_cpu` |
| `chacha_block_generic` | load/scalar_for_pointer_argument | `native_effect:may_write` |
| `chacha_permute` | load/store_at_verifier_log_end | None detected |
| `change_protection` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `tagged_pointer_candidate` |
| `check_brk_limits` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `check_vma_flags` | load/native_kfunc_permission | `native_effect:may_write`, `per_cpu` |
| `child_wait_callback` | load/btf_argument_type_incomplete | `container_of_candidate`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown` |
| `chrdev_open` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `clear_inode` | load/other_verifier_or_interleaved | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `clockevents_program_event` | codegen/error: couldn't allocate input reg for constraint '{cx}' at line 1747534 | `indirect_call`, `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `user_copy_candidate` |
| `commit_creds` | load/scalar_dereference | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:reference_count`, `per_cpu`, `pointer_traversal_candidate`, `user_copy` |
| `commit_merge` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `complete_walk` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `copy_creds` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count`, `user_copy` |
| `copy_files` | load/scalar_dereference | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `copy_fpstate_to_sigframe` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/fpu/signal.c:0:0: in function __SCT__tp_func_thermal_temperature void (ptr, ptr, ptr): Lo | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate`, `user_copy`, `user_copy_candidate` |
| `copy_from_kernel_nofault` | load/btf_argument_type_incomplete | `kernel_field_write`, `native_effect:may_write`, `per_cpu`, `user_copy_candidate` |
| `copy_from_kernel_nofault_allowed` | load/btf_argument_type_incomplete | `tagged_pointer_candidate` |
| `copy_fs` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `copy_fs_struct` | load/native_kfunc_permission | `allocation`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `copy_mm` | load/store_at_verifier_log_end | `allocation`, `allocation_escape`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `per_cpu` |
| `copy_namespaces` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `copy_oom_score_adj` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `copy_page_range` | extract/unavailable_native_import | `allocation`, `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `copy_process` | load/scalar_dereference | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count`, `user_copy` |
| `copy_sighand` | load/scalar_dereference | `allocation`, `allocation_escape`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `copy_signal` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `copy_string_kernel` | load/scalar_for_pointer_argument | `kernel_field_write`, `loop_no_static_bound`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:user_copy` |
| `copy_strings` | load/global_argument_type_unsupported | `kernel_field_write`, `loop_no_static_bound`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy`, `per_cpu`, `tagged_pointer_candidate`, `user_copy` |
| `copy_thread` | codegen/error: invalid operand in inline asm: 'movl %es,${0:k}' at line 2149298455 | `container_of_candidate`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `count` | entry/native_argument_count | `per_cpu`, `tagged_pointer_candidate`, `user_copy` |
| `count_mounts` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `pointer_traversal_candidate` |
| `cp_new_stat` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `user_copy`, `user_copy_candidate` |
| `cpu_util` | entry/native_btf_function_count_0 | `per_cpu` |
| `cputime_adjust` | load/scalar_for_pointer_argument | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `create_elf_tables` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy`, `per_cpu`, `tagged_pointer_candidate`, `user_copy`, `user_copy_candidate` |
| `create_init_stack_vma` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `per_cpu` |
| `create_pipe_files` | load/scalar_dereference | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu` |
| `crng_make_state` | load/scalar_for_pointer_argument | `interrupt_state`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `current_save_fsgs` | codegen/error: invalid operand in inline asm: 'movl %fs,${0:k}' at line 2148203989 | `interrupt_state`, `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `current_time` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown` |
| `d_add` | load/other_verifier_or_interleaved | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `d_alloc` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `reference_count` |
| `d_alloc_parallel` | codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2151111724 | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `reference_count`, `tagged_pointer_candidate` |
| `d_find_any_alias` | load/other_verifier_or_interleaved | `container_of_candidate`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `d_flags_for_inode` | load/store_at_verifier_log_end | `kernel_field_write` |
| `d_instantiate` | load/other_verifier_or_interleaved | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `d_invalidate` | load/other_verifier_or_interleaved | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `reference_count` |
| `d_lookup` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `d_lru_add` | load/store_at_verifier_log_end | `kernel_global_write`, `list_or_tree`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `d_lru_del` | load/store_at_verifier_log_end | `kernel_global_write`, `list_or_tree`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `d_make_persistent` | load/other_verifier_or_interleaved | `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `d_path` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `container_of_candidate`, `indirect_call`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu` |
| `d_same_name` | load/native_kfunc_permission | `indirect_call`, `user_copy_candidate` |
| `d_set_mounted` | load/other_verifier_or_interleaved | `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate`, `reference_count` |
| `d_splice_alias_ops` | load/unsupported_call_abi | `container_of_candidate`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `reference_count` |
| `d_walk` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_mm_filemap_add_to_page_cache void (ptr, ptr, ptr): Look | `container_of_candidate`, `indirect_call`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `deactivate_super` | load/atomic_at_verifier_log_end | `kernel_field_write`, `lock_acquire`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `default_send_IPI_single_phys` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `native_effect:may_write`, `per_cpu` |
| `delayed_put_pid` | load/native_kfunc_permission | `container_of_candidate`, `native_effect:free`, `native_effect:may_write` |
| `delayed_put_task_struct` | load/native_kfunc_permission | `container_of_candidate`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu`, `reference_count` |
| `delayed_uprobe_remove` | load/other_verifier_or_interleaved | `free`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `dentry_free` | load/native_readonly_access | `container_of_candidate`, `free`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu` |
| `dentry_needs_remove_privs` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:unknown` |
| `dentry_unlink_inode` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_release`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `reference_count` |
| `dequeue_entities` | load/typed_container_offset | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `per_cpu`, `tagged_pointer_candidate` |
| `dequeue_signal` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `dequeue_task_fair` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown` |
| `destroy_inode` | load/atomic_at_verifier_log_end | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `rcu` |
| `detach_if_pending` | load/typed_container_offset | `kernel_field_write`, `list_or_tree`, `native_effect:may_write` |
| `detach_task_ctx_data` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `devtmpfs_get_tree` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `devtmpfs_init_fs_context` | load/native_kfunc_permission | `native_effect:allocation`, `native_effect:may_write` |
| `direct_file_splice_eof` | load/kernel_call_limit | `indirect_call` |
| `direct_splice_actor` | load/scalar_dereference | `indirect_call`, `kernel_global_write`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `disassociate_ctty` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `dl_server_start` | load/store_at_verifier_log_end | `indirect_call`, `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown` |
| `dl_server_update_idle` | load/native_kfunc_permission | `native_effect:may_write` |
| `do_add_mount` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `do_arch_prctl_64` | extract/unavailable_native_import | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `user_copy_candidate` |
| `do_brk_flags` | load/scalar_dereference | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `reference_count` |
| `do_close_on_exec` | load/other_verifier_or_interleaved | `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `do_dec_rlimit_put_ucounts` | load/typed_container_offset | `kernel_field_write`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `do_dentry_open` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_irq_matrix_online void (ptr, ptr, ptr): Looks like the  | `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write` |
| `do_dup2` | load/atomic_at_verifier_log_end | `kernel_field_write`, `lock_release`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `reference_count` |
| `do_execveat_common` | load/unsupported_call_abi | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `native_effect:user_copy`, `per_cpu`, `pointer_traversal_candidate`, `user_copy` |
| `do_exit` | codegen/<inline asm>:1:2: error: invalid register/token name | `container_of_candidate`, `free`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `do_file_open` | load/scalar_dereference | `kernel_field_write`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `do_getname` | entry/native_argument_count | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:user_copy`, `user_copy` |
| `do_group_exit` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `do_idle` | codegen/<inline asm>:1:2: error: invalid register/token name | `indirect_call`, `interrupt_state`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:no_memory`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `do_lock_mount` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `pointer_traversal_candidate`, `reference_count` |
| `do_mmap` | codegen/error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array  | `kernel_field_write`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `per_cpu` |
| `do_mount` | load/btf_argument_type_incomplete | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `do_mprotect_pkey` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu`, `pointer_traversal_candidate` |
| `do_new_mount` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_sched_waking void (ptr, ptr, ptr): Looks like the BPF s | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown` |
| `do_notify_parent` | load/native_kfunc_permission | `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `do_open_execat` | load/native_kfunc_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:reference_count` |
| `do_output_char` | load/bounds_or_loop | `indirect_call`, `kernel_field_write` |
| `do_pipe2` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `user_copy`, `user_copy_candidate` |
| `do_prlimit` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `do_readlinkat` | load/scalar_for_pointer_argument | `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `native_effect:user_copy`, `pointer_traversal_candidate` |
| `do_sendfile` | load/scalar_for_pointer_argument | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:reference_count`, `per_cpu`, `tagged_pointer_candidate` |
| `do_sigaction` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:no_memory`, `per_cpu`, `pointer_traversal_candidate` |
| `do_sigaltstack` | entry/native_argument_count | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `do_splice_direct_actor` | load/scalar_dereference | `native_effect:may_write`, `native_effect:unknown` |
| `do_splice_read` | load/native_kfunc_permission | `indirect_call`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown` |
| `do_sys_open` | load/scalar_for_pointer_argument | `native_effect:may_write` |
| `do_sys_openat2` | load/scalar_for_pointer_argument | `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy`, `per_cpu` |
| `do_task_dead` | load/recursive_bpf_call | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `do_truncate` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `do_vmi_align_munmap` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu` |
| `do_vmi_munmap` | load/scalar_dereference | `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `do_wait` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `down_read` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `down_read_killable` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `down_read_trylock` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `loop_no_static_bound`, `per_cpu` |
| `down_write` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `down_write_killable` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `downgrade_write` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu` |
| `dput` | load/native_kfunc_permission | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu` |
| `dput_to_list` | codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2151111724 | `kernel_global_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu`, `reference_count` |
| `dup_fd` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `pointer_traversal_candidate`, `reference_count` |
| `dup_mm_exe_file` | load/unsupported_call_abi | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write` |
| `dup_mmap` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `native_effect:reference_count`, `per_cpu`, `pointer_traversal_candidate`, `reference_count` |
| `dup_task_struct` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `dup_user_cpus_ptr` | load/store_at_verifier_log_end | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `elf_load` | codegen/error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array  | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate`, `user_copy`, `user_copy_candidate` |
| `end_creating_path` | load/native_kfunc_permission | `container_of_candidate`, `list_or_tree`, `native_effect:lock_release`, `native_effect:may_write` |
| `end_dirop` | load/native_kfunc_permission | `lock_release`, `native_effect:lock_release`, `native_effect:may_write` |
| `enqueue_task_fair` | load/store_at_verifier_log_end | `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `tagged_pointer_candidate` |
| `enqueue_timer` | load/typed_container_offset | `kernel_field_write`, `list_or_tree`, `native_effect:may_write` |
| `entity_lag` | entry/native_btf_function_count_0 | `container_of_candidate` |
| `evict` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:unknown`, `per_cpu` |
| `exact_lock` | load/btf_argument_type_incomplete | `native_effect:may_write` |
| `exact_match` | load/other_verifier_or_interleaved | None detected |
| `exec_mmap` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `exec_task_namespaces` | load/scalar_dereference | `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `exit_files` | load/other_verifier_or_interleaved | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `exit_fs` | load/other_verifier_or_interleaved | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `exit_mmap` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `per_cpu` |
| `exit_robust_list` | load/native_kfunc_permission | `list_or_tree`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `exit_signals` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `exit_tasks_rcu_finish` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `exit_tasks_rcu_start` | load/scalar_dereference | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `expand_downwards` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `per_cpu` |
| `expand_files` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `pointer_traversal_candidate`, `rcu` |
| `f_dupfd` | load/scalar_dereference | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `fast_mix` | load/scalar_for_pointer_argument | None detected |
| `fc_mount` | load/native_kfunc_permission | `lock_release`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `fd_install` | load/scalar_dereference | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `fdget` | load/scalar_dereference | `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate` |
| `fdget_pos` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `native_effect:may_write`, `per_cpu`, `reference_count`, `tagged_pointer_candidate` |
| `fdget_raw` | load/scalar_dereference | `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate` |
| `file_close_fd` | load/scalar_dereference | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `file_close_fd_locked` | load/native_readonly_access | `native_effect:may_write` |
| `file_f_owner_release` | load/native_kfunc_permission | `free`, `native_effect:free`, `native_effect:may_write` |
| `file_init_path` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree` |
| `file_tty_write` | entry/native_btf_function_count_0 | `allocation`, `allocation_escape`, `free`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `filemap_get_entry` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `free`, `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `filemap_map_pages` | load/native_kfunc_permission | `free`, `kernel_field_write`, `kernel_global_write`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `reference_count` |
| `filename_create` | load/other_verifier_or_interleaved | `container_of_candidate`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu` |
| `filename_lookup` | load/other_verifier_or_interleaved | `kernel_field_write`, `list_or_tree`, `native_effect:free`, `native_effect:may_write`, `per_cpu` |
| `filename_symlinkat` | load/native_kfunc_permission | `indirect_call`, `list_or_tree`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `filp_flush` | load/native_kfunc_permission | `indirect_call`, `native_effect:allocation`, `native_effect:may_write`, `reference_count` |
| `finalize_exec` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `find_extend_vma_locked` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy` |
| `find_filesystem` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `loop_no_static_bound`, `native_effect:read_only`, `pointer_traversal_candidate` |
| `find_mergeable_anon_vma` | load/native_kfunc_permission | `native_effect:may_write` |
| `find_submount` | load/store_at_verifier_log_end | None detected |
| `find_task_by_pid_ns` | load/native_kfunc_permission | `container_of_candidate`, `native_effect:may_write` |
| `find_vmap_area` | load/scalar_for_pointer_argument | `container_of_candidate`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `finish_dput` | codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2151111724 | `indirect_call`, `kernel_global_write`, `list_or_tree`, `lock_release`, `loop_no_static_bound`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `reference_count` |
| `finish_fault` | load/pointer_integer_operation | `kernel_field_write`, `kernel_global_write`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `reference_count`, `tagged_pointer_candidate` |
| `finish_rcuwait` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `finish_swait` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `finish_task_switch` | entry/native_return_type | `indirect_call`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `per_cpu`, `pointer_traversal_candidate` |
| `finish_wait` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `flush_sigqueue` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `flush_sigqueue_mask` | entry/native_btf_function_count_0 | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `flush_smp_call_function_queue` | load/native_kfunc_permission | `interrupt_state`, `list_or_tree`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `flush_thread` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `flush_tlb_batched_pending` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `flush_tlb_func` | load/koperation_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu` |
| `flush_tlb_mm_range` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `per_cpu` |
| `flush_tlb_one_user` | load/koperation_permission | `per_cpu` |
| `folio_activate` | load/native_kfunc_permission | `native_effect:may_write` |
| `folio_add_file_rmap_ptes` | load/atomic_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `folio_add_lru_vma` | load/native_kfunc_permission | `native_effect:may_write` |
| `folio_add_new_anon_rmap` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `folio_batch_move_lru` | load/kernel_call_limit | `container_of_candidate`, `indirect_call`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu` |
| `folio_mark_accessed` | load/unknown_effect_pointer | `kernel_global_write`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `folio_remove_rmap_ptes` | load/atomic_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `folios_put_refs` | load/scalar_dereference | `free`, `kernel_field_write`, `kernel_global_write`, `lock_interrupt_state`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `reference_count` |
| `fpregs_mark_activate` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/fpu/core.c:0:0: in function __SCT__tp_func_writeback_sb_inodes_requeue void (ptr, ptr, pt | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `fpstate_reset` | load/store_at_verifier_log_end | `kernel_field_write` |
| `fpu__clear_user_states` | codegen/error: couldn't allocate input reg for constraint '{ax}' at line 2158972493 | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `per_cpu`, `user_copy_candidate` |
| `fpu__drop` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/fpu/core.c:0:0: in function __SCT__tp_func_irq_matrix_offline void (ptr, ptr, ptr): Looks | `kernel_global_write`, `native_effect:may_write`, `per_cpu`, `user_copy_candidate` |
| `fpu__restore_sig` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5894141 | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate`, `user_copy`, `user_copy_candidate` |
| `fpu_clone` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/fpu/core.c:0:0: in function __SCT__tp_func_x86_fpu_copy_dst void (ptr, ptr, ptr): Looks l | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `fpu_flush_thread` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `fput` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `reference_count` |
| `fput_close` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `reference_count` |
| `fput_close_sync` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `native_effect:free`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `reference_count` |
| `free_bprm` | load/native_kfunc_permission | `free`, `kernel_field_write`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `per_cpu` |
| `free_frozen_page_commit` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `free_fs_struct` | load/native_kfunc_permission | `free`, `list_or_tree`, `native_effect:free`, `native_effect:may_write` |
| `free_inode_nonrcu` | load/native_kfunc_permission | `free`, `native_effect:free`, `native_effect:may_write` |
| `free_pages` | load/native_kfunc_permission | `free`, `native_effect:free`, `native_effect:may_write` |
| `free_percpu` | load/btf_argument_type_incomplete | `allocation`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `free_pgd_range` | load/unsupported_call_abi | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:rcu`, `tagged_pointer_candidate` |
| `free_pgtables` | load/native_kfunc_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `free_pid` | load/typed_container_offset | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:reference_count`, `native_effect:unknown`, `pointer_traversal_candidate`, `rcu`, `reference_count` |
| `free_pipe_info` | load/kernel_call_limit | `free`, `indirect_call`, `kernel_field_write`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `pointer_traversal_candidate`, `reference_count` |
| `free_slab` | entry/native_parameter_type | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu` |
| `free_tail_page_prepare` | load/typed_container_offset | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `free_to_partial_list` | entry/native_argument_count | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu` |
| `free_to_pcs` | entry/native_argument_count | `kernel_field_write`, `kernel_global_write`, `per_cpu` |
| `free_uid` | load/native_kfunc_permission | `free`, `kernel_field_write`, `list_or_tree`, `lock_interrupt_state`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `free_unref_folios` | load/other_verifier_or_interleaved | `free`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `free_vmap_area_rb_augment_cb_rotate` | load/typed_container_offset | `container_of_candidate` |
| `futex_cleanup` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `futex_cleanup_begin` | load/atomic_at_verifier_log_end | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `futex_exec_release` | load/native_kfunc_permission | `kernel_field_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `futex_exit_release` | load/native_kfunc_permission | `kernel_field_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `futex_hash_free` | load/native_kfunc_permission | `free`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `generic_fillattr` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `generic_permission` | load/scalar_dereference | `native_effect:may_write`, `native_effect:read_only`, `per_cpu` |
| `generic_update_time` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `get_arg_page` | load/native_kfunc_permission | `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:user_copy`, `user_copy` |
| `get_free_pages_noprof` | load/native_kfunc_permission | `allocation`, `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `get_fs_type` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only` |
| `get_mm_exe_file` | load/native_kfunc_permission | `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `rcu` |
| `get_mountpoint` | load/other_verifier_or_interleaved | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count`, `tagged_pointer_candidate` |
| `get_next_ino` | load/atomic_at_verifier_log_end | `kernel_global_write`, `per_cpu` |
| `get_old_pud` | load/typed_container_offset | `native_effect:may_write`, `tagged_pointer_candidate` |
| `get_page_from_freelist` | codegen/error: kernel-src/mm/page_alloc.c:0:0: in function get_page_from_freelist void (i32, i32, i32, ptr, ptr): Looks like the BPF stack limit is exceeded. Please move large on s | `container_of_candidate`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `get_pid_task` | load/typed_container_offset | `kernel_field_write`, `kernel_global_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `get_random_bytes_user` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `get_random_u16` | load/native_kfunc_permission | `interrupt_state`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `get_random_u32` | load/native_kfunc_permission | `interrupt_state`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `get_random_u64` | load/native_kfunc_permission | `interrupt_state`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `get_sigframe` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate` |
| `get_signal` | load/unsupported_call_abi | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `get_task_exe_file` | load/other_verifier_or_interleaved | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `get_task_pid` | load/atomic_at_verifier_log_end | `kernel_global_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `get_user_pages_remote` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy`, `user_copy` |
| `get_vfs_caps_from_disk` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown` |
| `graft_tree` | load/native_kfunc_permission | `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `gup_vma_lookup` | codegen/error: kernel-src/mm/gup.c:1292:2: in function gup_vma_lookup void (ptr, i64, ptr): 0x5ffc2eeedcc0: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/mm/gup.c:1292:2 too many | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `handle_dots` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `handle_edge_irq` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `handle_irq_event` | load/store_at_verifier_log_end | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `handle_irq_event_percpu` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:unknown` |
| `handle_mm_fault` | extract/unavailable_native_import | `allocation`, `free`, `indirect_call`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `rcu`, `reference_count`, `tagged_pointer_candidate`, `user_copy`, `user_copy_candidate` |
| `handle_softirqs` | extract/unavailable_native_import | `indirect_call`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `tagged_pointer_candidate` |
| `has_pid_permissions` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only` |
| `hrtimer_reprogram` | entry/native_argument_count | `kernel_field_write`, `per_cpu` |
| `hrtimer_run_queues` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `hrtimer_setup` | load/btf_argument_type_incomplete | `native_effect:may_write` |
| `hrtimer_start_range_ns` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `hrtimer_try_to_cancel` | load/native_kfunc_permission | `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `hrtimer_update_next_event` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `i8042_aux_write` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `i8042_command` | load/scalar_for_pointer_argument | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `i8042_handle_data` | codegen/error: kernel-src/drivers/input/serio/i8042.c:588:3: in function i8042_handle_data void (i32, ptr): 0x5956ee1b38a0: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/drivers/ | `indirect_call`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `i8042_interrupt` | load/unsupported_call_abi | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `i8042_wait_write` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:unknown` |
| `i_callback` | load/kernel_call_limit | `container_of_candidate`, `free`, `indirect_call`, `native_effect:free`, `native_effect:may_write` |
| `igrab` | load/other_verifier_or_interleaved | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `in_group_p` | load/global_argument_type_unsupported | `loop_no_static_bound`, `per_cpu` |
| `inc_rlimit_get_ucounts` | load/typed_container_offset | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `pointer_traversal_candidate`, `user_copy` |
| `init_dl_entity` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `init_file` | entry/native_return_type | `kernel_field_write`, `reference_count` |
| `init_once.15498` | entry/native_btf_function_count_0 | `kernel_field_write`, `list_or_tree` |
| `inode_init_always_gfp` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `per_cpu` |
| `inode_init_owner` | load/scalar_dereference | `kernel_field_write`, `per_cpu` |
| `inode_io_list_del` | load/other_verifier_or_interleaved | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `inode_newsize_ok` | load/scalar_dereference | `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `inode_permission` | load/other_verifier_or_interleaved | `indirect_call`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `inode_set_ctime_current` | load/native_kfunc_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown` |
| `inode_set_ctime_to_ts` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `inode_update_time` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `inode_wait_for_writeback` | load/pointer_integer_operation | `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `input_set_capability` | load/unsupported_call_abi | `native_effect:allocation`, `native_effect:may_write` |
| `insert_vm_struct` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `insert_vmap_area` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write` |
| `insert_vmap_area_augment` | entry/native_argument_count | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `tagged_pointer_candidate` |
| `internal_add_timer` | load/native_kfunc_permission | `native_effect:may_write` |
| `invoke_rcu_core` | load/typed_container_offset | `interrupt_state`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `iput` | load/atomic_at_verifier_log_end | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `irq_can_handle_pm` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `irq_chip_ack_parent` | load/recursive_bpf_call | `indirect_call` |
| `irq_enter_rcu` | load/native_readonly_access | `kernel_global_write`, `per_cpu` |
| `irq_exit_rcu` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `is_valid_gup_args` | load/scalar_for_pointer_argument | None detected |
| `iter_file_splice_write` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/cpu/proc.c:0:0: in function __SCT__tp_func_rcu_utilization void (ptr, ptr, ptr): Looks li | `allocation`, `free`, `indirect_call`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `kernel_clone` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:read_only`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `kernel_fpu_begin_mask` | codegen/<inline asm>:1:2: error: invalid register/token name | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `kernel_fpu_end` | load/koperation_permission | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `kernel_init_pages` | load/bounds_or_loop | None detected |
| `kernel_read` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown` |
| `kernel_wait4` | load/scalar_for_pointer_argument | `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `tagged_pointer_candidate` |
| `kernfs_dop_revalidate` | load/native_kfunc_permission | `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `kernfs_iop_permission` | load/scalar_dereference | `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `kernfs_refresh_inode` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `kfree` | load/btf_argument_type_incomplete | `free`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `kfree_link` | load/btf_argument_type_incomplete | `free`, `native_effect:free`, `native_effect:may_write` |
| `kick_pool` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `tagged_pointer_candidate` |
| `kick_process` | load/recursive_bpf_call | `indirect_call`, `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `kill_fasync` | load/unsupported_call_abi | `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `kill_orphaned_pgrp` | load/native_kfunc_permission | `container_of_candidate`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `kmem_cache_alloc_from_sheaf_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `kernel_field_write`, `native_effect:may_write` |
| `kmem_cache_alloc_lru_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `kmem_cache_alloc_node_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `kmem_cache_alloc_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `kmem_cache_free` | load/btf_argument_type_incomplete | `free`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `kmem_cache_free_bulk` | load/scalar_for_pointer_argument | `free`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `kmem_cache_prefill_sheaf` | load/native_kfunc_permission | `allocation`, `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `kmem_cache_return_sheaf` | load/typed_container_offset | `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `kobj_lookup` | load/atomic_at_verifier_log_end | `indirect_call`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `kstrdup` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `native_effect:allocation`, `native_effect:may_write`, `native_effect:read_only` |
| `ksys_dup3` | load/scalar_dereference | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `tagged_pointer_candidate` |
| `ksys_mmap_pgoff` | codegen/error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array  | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu` |
| `ksys_read` | load/scalar_for_pointer_argument | `kernel_field_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `tagged_pointer_candidate` |
| `ksys_write` | load/scalar_for_pointer_argument | `kernel_field_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `tagged_pointer_candidate` |
| `ktime_expiry_to_cycles` | load/scalar_for_pointer_argument | `loop_no_static_bound` |
| `ktime_get` | load/scalar_dereference | `indirect_call`, `loop_no_static_bound`, `native_effect:read_only` |
| `ktime_get_coarse_real_ts64_mg` | load/unknown_effect_pointer | `loop_no_static_bound` |
| `ktime_get_update_offsets_now` | load/scalar_for_pointer_argument | `indirect_call`, `loop_no_static_bound`, `native_effect:read_only` |
| `ktime_get_with_offset` | load/bounds_or_loop | `indirect_call`, `loop_no_static_bound`, `native_effect:read_only` |
| `kvfree` | load/btf_argument_type_incomplete | `free`, `native_effect:free`, `native_effect:may_write` |
| `kvfree_call_rcu` | load/btf_argument_type_incomplete | `free`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu` |
| `lapic_next_deadline` | codegen/error: couldn't allocate input reg for constraint '{cx}' at line 3848177 | `user_copy_candidate` |
| `ldsem_down_read` | load/atomic_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `reference_count` |
| `legitimize_links` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `legitimize_root` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:may_write` |
| `link_path_walk` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_sched_process_wait void (ptr, ptr, ptr): Looks like the | `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `tagged_pointer_candidate`, `user_copy_candidate` |
| `list_lru_add` | load/btf_argument_type_incomplete | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `list_lru_del` | load/btf_argument_type_incomplete | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `load_elf_binary` | codegen/error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array  | `allocation`, `container_of_candidate`, `free`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:reference_count`, `native_effect:user_copy`, `per_cpu`, `pointer_traversal_candidate` |
| `load_elf_phdrs` | load/native_kfunc_permission | `allocation`, `free`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write` |
| `load_script` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `native_effect:read_only` |
| `lock_for_kill` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate`, `reference_count` |
| `lock_hrtimer_base` | load/native_kfunc_permission | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `lock_mm_and_find_vma` | load/native_kfunc_permission | `lock_acquire`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `lock_timer_base` | load/native_kfunc_permission | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `lock_vma_under_rcu` | load/native_kfunc_permission | `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `rcu` |
| `lookup_constant` | load/scalar_for_pointer_argument | `loop_no_static_bound`, `native_effect:read_only`, `pointer_traversal_candidate` |
| `lookup_dcache` | load/recursive_bpf_call | `indirect_call`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `lookup_fast` | load/recursive_bpf_call | `indirect_call`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `lookup_mnt` | load/native_kfunc_permission | `container_of_candidate`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu` |
| `lookup_one_qstr_excl` | load/native_kfunc_permission | `indirect_call`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `lookup_open` | entry/native_parameter_type | `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `lookup_slow` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `lru_activate` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `native_effect:may_write` |
| `lru_add` | load/atomic_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:may_write`, `per_cpu`, `rcu`, `tagged_pointer_candidate` |
| `lru_add_drain` | lower/opt: /workspaces/repository/.build/r-current-round/unified/units/units/11189.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `lru_add_drain_cpu` | load/native_kfunc_permission | `interrupt_state`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `make_visible` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `tagged_pointer_candidate` |
| `map_anon_folio_pte_nopf` | load/bounds_or_loop | `kernel_field_write`, `native_effect:may_write`, `reference_count`, `tagged_pointer_candidate` |
| `map_anon_folio_pte_pf` | entry/native_argument_count | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `map_vdso` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `may_create_dentry` | load/scalar_dereference | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `may_expand_vm` | codegen/error: kernel-src/mm/mmap.c:1346:3: in function may_expand_vm void (ptr, ptr, i64, ptr): 0x5dbe9b1db2c0: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/mm/mmap.c:1346:3 to | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `may_open` | load/native_kfunc_permission | `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `may_setattr` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `maybe_free_mountpoint` | load/other_verifier_or_interleaved | `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `memalloc_apply_gfp_scope` | load/scalar_dereference | `kernel_field_write`, `per_cpu` |
| `memdup_user` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `free`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:user_copy`, `user_copy` |
| `memfd_check_seals_mmap` | load/typed_container_offset | `container_of_candidate` |
| `memory_open` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write` |
| `migrate_task_rq_fair` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `mlock_drain_local` | load/native_kfunc_permission | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `mlock_future_ok` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `mm_alloc` | load/native_kfunc_permission | `allocation`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `mm_get_unmapped_area_vmflags` | load/scalar_dereference | `native_effect:may_write`, `per_cpu` |
| `mm_init` | entry/native_argument_count | `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `mm_release` | extract/unavailable_native_import | `interrupt_state`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `user_copy_candidate` |
| `mmap_action_complete` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `mmap_action_prepare` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `mmap_read_lock_maybe_expand` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `mmap_region` | codegen/error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array  | `indirect_call`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `reference_count` |
| `mnt_add_to_ns` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write` |
| `mnt_drop_write` | load/native_kfunc_permission | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `mnt_get_write_access` | load/typed_container_offset | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `per_cpu`, `tagged_pointer_candidate` |
| `mnt_put_write_access` | load/typed_container_offset | `kernel_field_write`, `kernel_global_write`, `per_cpu` |
| `mnt_want_write` | load/native_readonly_access | `kernel_global_write`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `mnt_warn_timestamp_expiry` | codegen/error: kernel-src/fs/namespace.c:3317:3: in function mnt_warn_timestamp_expiry void (ptr, ptr, ptr): 0x636068351970: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/fs/name | `free`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown` |
| `mntput_no_expire` | load/other_verifier_or_interleaved | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `mod_node_page_state` | load/other_verifier_or_interleaved | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `per_cpu` |
| `mount_capable` | load/scalar_dereference | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `mount_too_revealing` | load/scalar_dereference | `container_of_candidate`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `per_cpu`, `pointer_traversal_candidate` |
| `move_page_tables` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `tagged_pointer_candidate` |
| `mprotect_fixup` | load/scalar_dereference | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `native_effect:user_copy`, `per_cpu` |
| `mprotect_folio_pte_batch` | load/bounds_or_loop | None detected |
| `mutex_trylock` | load/atomic_at_verifier_log_end | `lock_acquire`, `loop_no_static_bound`, `per_cpu` |
| `n_tty_write` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `namespace_unlock` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `pointer_traversal_candidate`, `rcu` |
| `native_send_call_func_single_ipi` | load/recursive_bpf_call | `native_effect:may_write`, `native_effect:unknown` |
| `native_smp_send_reschedule` | load/recursive_bpf_call | `native_effect:may_write`, `native_effect:unknown` |
| `nd_jump_link` | load/scalar_dereference | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `per_cpu` |
| `nd_jump_root` | load/scalar_dereference | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `new_inode` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `new_slab` | load/kernel_call_limit | `allocation`, `indirect_call`, `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write`, `native_effect:reference_count`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `next_uptodate_folio` | load/pointer_integer_operation | `free`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `note_gp_changes` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `note_interrupt` | load/unsupported_call_abi | `kernel_field_write`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `notifier_call_chain` | load/recursive_bpf_call | `indirect_call`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `notify_change` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown` |
| `override_release` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `user_copy`, `user_copy_candidate` |
| `page_cache_pipe_buf_confirm` | load/pointer_integer_operation | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `page_cache_pipe_buf_release` | load/pointer_integer_operation | `free`, `kernel_field_write`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count`, `tagged_pointer_candidate` |
| `path_get` | load/typed_container_offset | `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `path_init` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `tagged_pointer_candidate` |
| `path_lookupat` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `path_mount` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_initcall_start void (ptr, ptr, ptr): Looks like the BPF | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:no_memory`, `native_effect:read_only`, `native_effect:unknown`, `per_cpu`, `tagged_pointer_candidate` |
| `path_openat` | load/kernel_call_limit | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `path_parentat` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `path_put` | load/native_kfunc_permission | `container_of_candidate`, `list_or_tree`, `native_effect:may_write` |
| `pcpu_alloc_area` | load/native_kfunc_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:read_only` |
| `pcpu_alloc_noprof` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `per_cpu`, `pointer_traversal_candidate` |
| `pcpu_block_refresh_hint` | entry/native_btf_function_count_0 | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:read_only` |
| `pcpu_block_update` | load/store_at_verifier_log_end | `kernel_field_write` |
| `pcpu_block_update_hint_alloc` | load/bounds_or_loop | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:read_only` |
| `pcpu_chunk_refresh_hint` | load/store_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write` |
| `pcpu_chunk_relocate` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree` |
| `pcpu_find_block_fit` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:may_write`, `native_effect:read_only` |
| `pcpu_free_area` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:read_only` |
| `pcpu_next_fit_region` | load/scalar_for_pointer_argument | None detected |
| `pcpu_next_md_free_region` | load/scalar_for_pointer_argument | None detected |
| `perf_adjust_freq_unthr_context` | load/other_verifier_or_interleaved | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `perf_event_comm` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown` |
| `perf_event_exec` | load/native_kfunc_permission | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `perf_event_exit_task` | load/atomic_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `pointer_traversal_candidate` |
| `perf_event_exit_task_context` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `rcu`, `reference_count` |
| `perf_event_fork` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `native_effect:reference_count`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `perf_event_init_task` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:read_only`, `per_cpu`, `pointer_traversal_candidate`, `reference_count` |
| `perf_event_mmap` | load/scalar_dereference | `allocation`, `free`, `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:no_memory`, `native_effect:read_only`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `perf_event_namespaces` | load/native_kfunc_permission | `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `perf_event_task` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:unknown` |
| `perf_event_task_tick` | load/native_readonly_access | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `perf_lock_task_context` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `perf_pin_task_context` | load/native_kfunc_permission | `kernel_field_write`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `pgd_alloc` | load/native_kfunc_permission | `allocation`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `pgd_free` | load/other_verifier_or_interleaved | `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `pick_link` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `per_cpu` |
| `pick_next_entity` | load/typed_container_offset | `container_of_candidate`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `pick_next_task_fair` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `pick_task_fair` | load/native_kfunc_permission | `container_of_candidate`, `loop_no_static_bound`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `pid_child_should_wake` | load/typed_container_offset | None detected |
| `pid_delete_dentry` | load/typed_container_offset | `container_of_candidate` |
| `pid_revalidate` | load/typed_container_offset | `container_of_candidate`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `pid_vnr` | load/scalar_dereference | `per_cpu` |
| `pidfs_add_pid` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `tagged_pointer_candidate` |
| `pidfs_exit` | load/other_verifier_or_interleaved | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `pidfs_free_pid` | load/native_kfunc_permission | `free`, `list_or_tree`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:may_write` |
| `pidfs_remove_pid` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `tagged_pointer_candidate` |
| `pipe_lock` | load/atomic_at_verifier_log_end | `lock_acquire`, `native_effect:may_write`, `per_cpu` |
| `pipe_release` | load/native_readonly_access | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `pipe_unlock` | load/atomic_at_verifier_log_end | `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `place_entity` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `pmd_install` | load/pointer_integer_operation | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `post_init_entity_util_avg` | load/native_readonly_access | `kernel_field_write`, `per_cpu` |
| `prep_compound_page` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `tagged_pointer_candidate` |
| `prep_new_page` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `prepare_creds` | load/native_kfunc_permission | `allocation`, `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write`, `per_cpu`, `reference_count` |
| `prepare_to_swait_event` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `prepare_to_wait_event` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `prepend` | load/scalar_for_pointer_argument | `kernel_field_write`, `native_effect:may_write` |
| `prepend_name` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `native_effect:may_write` |
| `prepend_path` | load/typed_container_offset | `container_of_candidate`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `proc_alloc_inode` | load/native_kfunc_permission | `allocation`, `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write` |
| `proc_evict_inode` | load/native_kfunc_permission | `container_of_candidate`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu` |
| `proc_exe_link` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count` |
| `proc_free_inode` | load/typed_container_offset | `container_of_candidate`, `free`, `native_effect:free`, `native_effect:may_write` |
| `proc_invalidate_siblings_dcache` | load/other_verifier_or_interleaved | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu` |
| `proc_pid_evict_inode` | load/other_verifier_or_interleaved | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `proc_pid_get_link` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:unknown` |
| `proc_pid_instantiate` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `proc_pid_lookup` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:read_only`, `per_cpu`, `rcu`, `reference_count` |
| `proc_pid_make_base_inode` | entry/native_argument_count | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `proc_pid_make_inode` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `proc_pid_permission` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu`, `reference_count` |
| `proc_pid_readlink` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `allocation`, `free`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:unknown`, `user_copy`, `user_copy_candidate` |
| `proc_pident_instantiate` | load/scalar_dereference | `container_of_candidate`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `proc_pident_lookup` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:read_only`, `pointer_traversal_candidate`, `rcu`, `reference_count` |
| `proc_root_lookup` | load/native_kfunc_permission | `container_of_candidate`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu` |
| `proc_self_get_link` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `allocation_escape`, `kernel_field_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:may_write`, `per_cpu` |
| `proc_tgid_base_lookup` | load/typed_container_offset | `container_of_candidate`, `native_effect:may_write`, `native_effect:rcu` |
| `process_echoes` | load/native_readonly_access | `indirect_call`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `ps2_command` | load/scalar_for_pointer_argument | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `ps2_do_sendbyte` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `ps2_handle_response` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `ps2_interrupt` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `ps2pp_detect` | load/unsupported_call_abi | `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown` |
| `psmouse_apply_defaults` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `psmouse_pre_receive_byte` | load/unsupported_call_abi | `container_of_candidate`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `psmouse_try_protocol` | load/scalar_for_pointer_argument | `indirect_call`, `native_effect:may_write` |
| `pte_alloc_one` | load/native_kfunc_permission | `allocation`, `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `pte_offset_map_lock` | load/native_kfunc_permission | `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu` |
| `pte_offset_map_rw_nolock` | load/native_kfunc_permission | `native_effect:may_write` |
| `ptep_clear_flush` | load/atomic_at_verifier_log_end | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `ptrace_may_access` | load/other_verifier_or_interleaved | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `put_arg_page` | load/pointer_integer_operation | `free`, `kernel_field_write`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count`, `tagged_pointer_candidate` |
| `put_files_struct` | load/atomic_at_verifier_log_end | `free`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `put_fs_context` | load/kernel_call_limit | `free`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:may_write`, `native_effect:rcu`, `pointer_traversal_candidate`, `reference_count` |
| `put_pid` | load/typed_container_offset | `free`, `native_effect:free`, `native_effect:list_or_tree`, `native_effect:may_write`, `reference_count` |
| `put_pipe_info` | load/other_verifier_or_interleaved | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `put_prev_task_fair` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `put_prev_task_idle` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `put_task_stack` | load/atomic_at_verifier_log_end | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu`, `reference_count` |
| `put_task_struct_rcu_user` | load/atomic_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `rcu`, `reference_count` |
| `put_ucounts` | load/atomic_at_verifier_log_end | `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `tagged_pointer_candidate` |
| `putname` | load/store_at_verifier_log_end | `free`, `kernel_field_write`, `native_effect:free`, `native_effect:may_write` |
| `queued_spin_lock_slowpath` | load/recursive_bpf_call | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `raise_softirq` | load/native_kfunc_permission | `interrupt_state`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `randomize_page` | load/native_kfunc_permission | `native_effect:may_write` |
| `randomize_stack_top` | load/scalar_dereference | `native_effect:may_write`, `per_cpu` |
| `raw_irqentry_exit_cond_resched` | load/scalar_dereference | `native_effect:may_write`, `per_cpu` |
| `rcu_accelerate_cbs` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `rcu_advance_cbs` | load/native_kfunc_permission | `native_effect:may_write` |
| `rcu_core` | load/kernel_call_limit | `indirect_call`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `rcu_core_si` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:unknown` |
| `rcu_gp_cleanup` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `rcu_gp_fqs_loop` | codegen/<inline asm>:1:2: error: invalid register/token name | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `rcu_gp_init` | codegen/<inline asm>:1:2: error: invalid register/token name | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `rcu_gp_kthread_wake` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `rcu_gp_slow` | load/scalar_dereference | `native_effect:may_write` |
| `rcu_gpnum_ovf` | load/store_at_verifier_log_end | `kernel_field_write` |
| `rcu_note_context_switch` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:may_write`, `per_cpu` |
| `rcu_qs` | load/store_at_verifier_log_end | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `rcu_report_qs_rdp` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `rcu_report_qs_rnp` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `rcu_sched_clock_irq` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `rcu_segcblist_accelerate` | load/store_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `pointer_traversal_candidate` |
| `rcu_segcblist_advance` | load/store_at_verifier_log_end | `kernel_field_write`, `pointer_traversal_candidate` |
| `rcu_segcblist_extract_done_cbs` | load/store_at_verifier_log_end | `kernel_field_write`, `pointer_traversal_candidate` |
| `rcu_stall_kick_kthreads` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `rcu_start_this_gp` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `recalc_sigpending` | load/native_kfunc_permission | `native_effect:may_write`, `per_cpu` |
| `recalc_sigpending_tsk` | load/unknown_effect_pointer | None detected |
| `redirected_tty_write` | load/unsupported_call_abi | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `native_effect:unknown`, `reference_count` |
| `release_pages` | load/global_argument_type_unsupported | `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `release_task` | load/atomic_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:reference_count`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `relocate_vma_down` | load/native_kfunc_permission | `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `remove_entity_load_avg` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `remove_vma` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `native_effect:free`, `native_effect:may_write`, `native_effect:reference_count` |
| `restore_altstack` | load/native_kfunc_permission | `container_of_candidate`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:user_copy`, `per_cpu`, `user_copy` |
| `restore_fpregs_from_fpstate` | codegen/error: couldn't allocate input reg for constraint '{cx}' at line 3397269 | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `per_cpu`, `user_copy_candidate` |
| `restore_nameidata` | load/scalar_dereference | `free`, `kernel_field_write`, `native_effect:free`, `native_effect:may_write`, `per_cpu` |
| `ret_from_fork` | codegen/error: couldn't allocate input reg for constraint '{ax}' at line 2149593639 | `indirect_call`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `run_timer_softirq` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/time/timer.c:0:0: in function __SCT__tp_func_writeback_wake_background void (ptr, ptr, ptr): Looks | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `rw_verify_area` | load/scalar_dereference | None detected |
| `sane_fdtable_size` | entry/native_btf_function_count_0 | `native_effect:read_only` |
| `save_fpregs_to_fpstate` | codegen/error: couldn't allocate input reg for constraint '{ax}' at line 2158957665 | `kernel_field_write`, `user_copy_candidate` |
| `sched_balance_rq` | codegen/error: <unknown>:0:0: in function sched_balance_rq void (ptr): unsupported dynamic stack allocation | `container_of_candidate`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `sched_balance_softirq` | codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2151041771 | `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `sched_balance_trigger` | load/typed_container_offset | `native_effect:may_write` |
| `sched_cgroup_fork` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `sched_exec` | load/native_kfunc_permission | `indirect_call`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `sched_fork` | load/store_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `sched_tick` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `sched_ttwu_pending` | codegen/<inline asm>:1:2: error: invalid register/token name | `container_of_candidate`, `interrupt_state`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `sched_use_asym_prio` | entry/native_parameter_type | `loop_no_static_bound`, `per_cpu`, `pointer_traversal_candidate` |
| `schedule` | load/scalar_dereference | `kernel_global_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `schedule_tail` | load/native_kfunc_permission | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `schedule_timeout` | load/unsupported_call_abi | `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `select_collect` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `per_cpu` |
| `select_task_rq_fair` | load/scalar_dereference | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:read_only`, `per_cpu`, `pointer_traversal_candidate` |
| `serial8250_default_handle_irq` | load/recursive_bpf_call | `indirect_call`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `serial8250_handle_irq` | load/native_kfunc_permission | `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `serial8250_handle_irq_locked` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown` |
| `serial8250_interrupt` | codegen/<inline asm>:1:2: error: invalid register/token name | `container_of_candidate`, `indirect_call`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `serial8250_modem_status` | load/recursive_bpf_call | `indirect_call`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `serial8250_start_tx` | codegen/<inline asm>:1:2: error: invalid register/token name | `indirect_call`, `kernel_field_write`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `serial8250_tx_chars` | codegen/error: kernel-src/include/linux/serial_core.h:811:2: in function serial8250_tx_chars void (ptr, ptr): Looks like the BPF stack limit is exceeded. Please move large on stack | `indirect_call`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `serio_interrupt` | load/native_kfunc_permission | `indirect_call`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `set_cred_ucounts` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `set_dumpable` | load/atomic_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound` |
| `set_mm_exe_file` | load/atomic_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `set_next_task_fair` | load/store_at_verifier_log_end | `container_of_candidate`, `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `set_next_task_idle` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `set_normalized_timespec64` | load/store_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound` |
| `set_personality_64bit` | load/bounds_or_loop | `container_of_candidate`, `kernel_field_write`, `per_cpu` |
| `set_pte_range` | load/bounds_or_loop | `kernel_field_write`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `set_root.14227` | entry/native_btf_function_count_0 | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `set_task_cpu` | load/typed_container_offset | `indirect_call`, `kernel_field_write`, `native_effect:may_write` |
| `set_task_max_allowed_capacity` | load/typed_container_offset | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `set_tracefs_inode_owner` | load/typed_container_offset | `kernel_field_write` |
| `setattr_copy` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only` |
| `setattr_prepare` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `per_cpu` |
| `setattr_should_drop_sgid` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:read_only` |
| `setattr_should_drop_suidgid` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `setup_arg_pages` | load/unsupported_call_abi | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `setup_mnt` | load/atomic_at_verifier_log_end | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `setup_new_exec` | load/scalar_dereference | `kernel_field_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `shmem_alloc_inode` | load/native_kfunc_permission | `allocation`, `native_effect:allocation`, `native_effect:may_write` |
| `shmem_fault` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `shmem_file_open` | load/store_at_verifier_log_end | `kernel_field_write` |
| `shmem_file_read_iter` | load/native_kfunc_permission | `free`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `pointer_traversal_candidate`, `reference_count` |
| `shmem_file_splice_read` | load/scalar_dereference | `free`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `pointer_traversal_candidate`, `reference_count` |
| `shmem_free_fc` | load/native_kfunc_permission | `free`, `native_effect:free`, `native_effect:may_write` |
| `shmem_get_folio_gfp` | entry/native_btf_function_count_0 | `allocation`, `allocation_escape`, `container_of_candidate`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:reference_count`, `pointer_traversal_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `shmem_get_inode` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `shmem_get_unmapped_area` | load/scalar_dereference | `native_effect:may_write`, `per_cpu` |
| `shmem_getattr` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `shmem_init_fs_context` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `kernel_field_write`, `native_effect:allocation`, `native_effect:may_write`, `per_cpu` |
| `shmem_init_inode` | load/btf_argument_type_incomplete | `kernel_field_write`, `list_or_tree` |
| `shmem_mmap_prepare` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown` |
| `shmem_parse_monolithic` | load/btf_argument_type_incomplete | `native_effect:may_write`, `native_effect:unknown` |
| `shmem_parse_one` | load/unsupported_call_abi | `kernel_field_write`, `list_or_tree`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown` |
| `shmem_reserve_inode` | load/unsupported_call_abi | `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `shmem_symlink` | codegen/error: <unknown>:0:0: in function shmem_symlink void (ptr, ptr, ptr, ptr, ptr): unsupported dynamic stack allocation | `allocation`, `allocation_escape`, `container_of_candidate`, `free`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `reference_count` |
| `shrink_dcache_tree` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `shrink_dentry_list` | load/other_verifier_or_interleaved | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `sighand_ctor` | load/btf_argument_type_incomplete | `kernel_field_write`, `list_or_tree` |
| `signal_setup_done` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `signal_wake_up_state` | load/unknown_effect_pointer | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `simple_lookup` | load/other_verifier_or_interleaved | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `simple_offset_add` | load/pointer_integer_operation | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `simple_read_from_buffer` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `user_copy`, `user_copy_candidate` |
| `simple_setattr` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `slab_alloc_node` | entry/native_btf_function_count_0 | `allocation`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `slab_free` | entry/native_argument_count | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `special_mapping_fault` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `reference_count`, `tagged_pointer_candidate` |
| `splice_direct_to_actor` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/cpu/proc.c:0:0: in function __SCT__tp_func_pelt_se_tp void (ptr, ptr, ptr): Looks like th | `indirect_call`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate` |
| `splice_file_to_pipe` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:unknown` |
| `splice_folio_into_pipe` | load/typed_container_offset | `kernel_field_write`, `loop_no_static_bound`, `pointer_traversal_candidate`, `reference_count` |
| `splice_from_pipe_next` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `start_dl_timer` | load/typed_container_offset | `container_of_candidate`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `reference_count` |
| `start_thread` | extract/unavailable_native_import | `interrupt_state`, `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `user_copy_candidate` |
| `step_into_slowpath` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `native_effect:unknown` |
| `strndup_user` | entry/LLVM ERROR: publish_entry_nonstruct_pointer_result | `allocation`, `container_of_candidate`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:user_copy`, `user_copy` |
| `swake_up_locked` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `swake_up_one` | load/native_kfunc_permission | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `switch_fpu_return` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/kernel/fpu/core.c:0:0: in function __SCT__tp_func_bpf_trace_printk void (ptr, ptr, ptr): Looks l | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `switch_mm_irqs_off` | codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2149122508 | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `tagged_pointer_candidate` |
| `switch_task_namespaces` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `sync_lazytime` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `task_clear_jobctl_pending` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `task_dead_fair` | load/native_kfunc_permission | `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `task_dump_owner` | load/other_verifier_or_interleaved | `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate` |
| `task_fork_fair` | load/native_kfunc_permission | `native_effect:may_write` |
| `task_tick_fair` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `task_tick_idle` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `task_work_add` | load/store_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `task_work_run` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `tear_down_vmas` | load/store_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `reference_count` |
| `terminate_walk` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu` |
| `thread_group_cputime` | load/scalar_dereference | `container_of_candidate`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `tick_handle_periodic` | load/store_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `tick_periodic` | load/other_verifier_or_interleaved | `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `timekeeping_update_from_shadow` | entry/native_btf_function_count_0 | `kernel_field_write`, `kernel_global_write`, `native_effect:may_write`, `native_effect:unknown` |
| `tlb_finish_mmu` | load/store_at_verifier_log_end | `free`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:free`, `native_effect:may_write` |
| `tlb_flush_mmu` | load/native_kfunc_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `tagged_pointer_candidate` |
| `tlb_remove_table` | load/btf_argument_type_incomplete | `kernel_field_write`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `rcu` |
| `tlb_table_flush` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `rcu` |
| `to_shrink_list` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:list_or_tree`, `native_effect:may_write`, `per_cpu` |
| `touch_atime` | load/native_kfunc_permission | `indirect_call`, `kernel_global_write`, `list_or_tree`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `tracefs_permission` | load/native_kfunc_permission | `native_effect:may_write` |
| `tracefs_setattr` | load/typed_container_offset | `kernel_field_write`, `native_effect:may_write` |
| `trackpoint_detect` | codegen/error: kernel-src/drivers/input/mouse/trackpoint.c:508:2: in function trackpoint_detect void (ptr, i1, ptr): 0x5e9fcbca1ca0: i64 = GlobalAddress<ptr @_dev_info> 0, kernel-s | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:read_only` |
| `truncate_inode_pages_final` | load/unknown_effect_pointer | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `truncate_inode_pages_range` | codegen/error: kernel-src/mm/truncate.c:0:0: in function truncate_inode_pages_range void (ptr, i64, i64, ptr): Looks like the BPF stack limit is exceeded. Please move large on stac | `free`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `truncate_pagecache` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `truncate_setsize` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `try_grab_folio` | load/atomic_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `reference_count` |
| `try_release_thread_stack_to_cache` | load/native_readonly_access | `kernel_global_write`, `per_cpu` |
| `try_to_unlazy` | load/native_kfunc_permission | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `rcu` |
| `try_to_wake_up` | codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2149605593 | `indirect_call`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `tsc_verify_tsc_adjust` | codegen/error: couldn't allocate output register for constraint '{ax}' at line 2387014 | `kernel_field_write`, `native_effect:may_write`, `per_cpu`, `user_copy_candidate` |
| `ttwu_do_activate` | load/kernel_call_limit | `indirect_call`, `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `ttwu_queue_wakelist` | load/typed_container_offset | `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `tty_kref_put` | load/atomic_at_verifier_log_end | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `reference_count` |
| `tty_ldisc_ref_wait` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu` |
| `tty_port_default_wakeup` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `tty_port_tty_get` | load/native_kfunc_permission | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `tty_update_time` | load/other_verifier_or_interleaved | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `tty_wakeup` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `tty_write_lock` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `native_effect:lock_acquire`, `native_effect:may_write`, `per_cpu` |
| `uart_flush_chars` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `uart_start` | load/native_readonly_access | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `uart_write` | load/scalar_for_pointer_argument | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `uart_write_room` | load/native_readonly_access | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `unlink_anon_vmas` | load/native_kfunc_permission | `container_of_candidate`, `free`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `unlink_file_vma_batch_add` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `unlink_file_vma_batch_process` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `pointer_traversal_candidate` |
| `unlock_page` | load/pointer_integer_operation | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `tagged_pointer_candidate` |
| `unmap_mapping_pages` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `unmap_region` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:free`, `native_effect:may_write`, `per_cpu` |
| `unmap_vmas` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu` |
| `unmapped_area_topdown` | load/scalar_dereference | `loop_no_static_bound`, `native_effect:may_write`, `per_cpu` |
| `unshare_fd` | load/scalar_for_pointer_argument | `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `unshare_files` | load/native_kfunc_permission | `kernel_field_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `unshare_sighand` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `unwind_deferred_task_exit` | load/scalar_dereference | `list_or_tree`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `up_read` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `up_write` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `update_curr` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `update_curr_dl_se` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:unknown` |
| `update_deadline` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `update_dl_rq_load_avg` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only` |
| `update_group_capacity` | load/store_at_verifier_log_end | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate` |
| `update_other_load_avgs` | load/native_kfunc_permission | `native_effect:may_write` |
| `update_process_times` | load/native_kfunc_permission | `kernel_global_write`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu` |
| `update_rq_clock` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `per_cpu` |
| `update_rt_rq_load_avg` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write`, `native_effect:read_only` |
| `update_se` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `update_vsyscall` | load/scalar_dereference | `kernel_field_write`, `loop_no_static_bound` |
| `update_wall_time` | load/unsupported_call_abi | `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `uprobe_clear_state` | load/atomic_at_verifier_log_end | `free`, `kernel_field_write`, `kernel_global_write`, `lock_acquire`, `lock_release`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu`, `reference_count`, `tagged_pointer_candidate` |
| `uprobe_copy_process` | load/unsupported_call_abi | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `per_cpu`, `pointer_traversal_candidate`, `rcu`, `rcu_pointer_load_candidate` |
| `uprobe_deny_signal` | load/scalar_dereference | `kernel_field_write`, `per_cpu` |
| `uprobe_end_dup_mmap` | load/native_readonly_access | `kernel_global_write`, `native_effect:may_write`, `per_cpu` |
| `uprobe_free_utask` | load/store_at_verifier_log_end | `free`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `per_cpu`, `pointer_traversal_candidate` |
| `uprobe_mmap` | codegen/error: kernel-src/kernel/events/uprobes.c:347:2: in function uprobe_mmap void (ptr, ptr): 0x5bc19ff68c30: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/kernel/events/upro | `container_of_candidate`, `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `native_effect:unknown`, `native_effect:user_copy`, `per_cpu`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `uprobe_munmap` | load/native_kfunc_permission | `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `uprobe_start_dup_mmap` | load/native_readonly_access | `kernel_global_write`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `user_disable_single_step` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `native_effect:may_write` |
| `user_path_at` | load/native_kfunc_permission | `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:user_copy` |
| `va_alloc` | entry/native_btf_function_count_0 | `allocation`, `container_of_candidate`, `free`, `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown`, `per_cpu`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `vdso_fault` | load/store_at_verifier_log_end | `kernel_field_write`, `reference_count`, `tagged_pointer_candidate` |
| `vfs_create_mount` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `vfs_fstatat` | load/scalar_for_pointer_argument | `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:user_copy` |
| `vfs_get_tree` | codegen/<inline asm>:1:2: error: invalid register/token name | `indirect_call`, `kernel_field_write`, `native_effect:may_write` |
| `vfs_getattr_nosec` | load/store_at_verifier_log_end | `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:may_write` |
| `vfs_parse_fs_param` | codegen/error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/kallsyms.c:0:0: in function __SCT__tp_func_pelt_rt_tp void (ptr, ptr, ptr): Looks like the BPF sta | `indirect_call`, `kernel_field_write`, `list_or_tree`, `native_effect:free`, `native_effect:may_write`, `native_effect:read_only` |
| `vfs_parse_fs_param_source` | load/unsupported_call_abi | `kernel_field_write`, `list_or_tree`, `native_effect:free`, `native_effect:may_write`, `native_effect:read_only` |
| `vfs_parse_fs_qstr` | codegen/error: <unknown>:0:0: in function vfs_parse_fs_qstr void (ptr, ptr, ptr, ptr): unsupported dynamic stack allocation | `allocation`, `free`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:unknown` |
| `vfs_parse_monolithic_sep` | load/btf_argument_type_incomplete | `indirect_call`, `loop_no_static_bound`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `native_effect:read_only` |
| `vfs_read` | load/native_kfunc_permission | `indirect_call`, `native_effect:read_only`, `per_cpu` |
| `vfs_readlink` | codegen/error: couldn't allocate output register for constraint '{cx}' at line 5116026 | `indirect_call`, `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:read_only`, `user_copy`, `user_copy_candidate` |
| `vfs_statx` | load/native_kfunc_permission | `loop_no_static_bound`, `native_effect:may_write` |
| `vfs_statx_path` | load/native_kfunc_permission | `kernel_field_write`, `list_or_tree`, `native_effect:may_write`, `native_effect:unknown` |
| `vfs_write` | load/native_kfunc_permission | `indirect_call`, `kernel_global_write`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:read_only`, `per_cpu` |
| `vm_area_alloc` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `kernel_field_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:may_write` |
| `vm_area_dup` | load/native_kfunc_permission | `allocation`, `allocation_escape`, `free`, `kernel_field_write`, `list_or_tree`, `native_effect:allocation`, `native_effect:free`, `native_effect:may_write`, `reference_count` |
| `vm_area_free` | load/native_kfunc_permission | `free`, `kernel_field_write`, `native_effect:free`, `native_effect:may_write`, `native_effect:reference_count`, `reference_count` |
| `vm_brk_flags` | load/scalar_dereference | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `per_cpu` |
| `vm_mmap_pgoff` | codegen/error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array  | `kernel_field_write`, `list_or_tree`, `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `vm_normal_page` | load/other_verifier_or_interleaved | `native_effect:may_write` |
| `vm_stat_account` | load/store_at_verifier_log_end | `kernel_field_write` |
| `vm_unmapped_area` | load/native_kfunc_permission | `native_effect:may_write` |
| `vma_complete` | load/native_kfunc_permission | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `lock_release`, `loop_no_static_bound`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:reference_count`, `pointer_traversal_candidate`, `reference_count` |
| `vma_expand` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `vma_interval_tree_augment_rotate` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write` |
| `vma_interval_tree_insert` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown` |
| `vma_interval_tree_insert_after` | load/typed_container_offset | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown` |
| `vma_interval_tree_remove` | load/bounds_or_loop | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `tagged_pointer_candidate` |
| `vma_link` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `reference_count` |
| `vma_link_file` | load/native_kfunc_permission | `lock_acquire`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `vma_merge_new_range` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:may_write` |
| `vma_modify` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:allocation`, `native_effect:free`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `vma_modify_flags` | load/native_kfunc_permission | `native_effect:may_write` |
| `vma_prepare` | load/native_kfunc_permission | `container_of_candidate`, `list_or_tree`, `lock_acquire`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:may_write` |
| `vma_set_page_prot` | load/native_kfunc_permission | `kernel_field_write`, `native_effect:may_write` |
| `vma_shrink` | load/store_at_verifier_log_end | `kernel_field_write`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write` |
| `vma_wants_writenotify` | load/native_kfunc_permission | `native_effect:may_write` |
| `vms_complete_munmap_vmas` | load/scalar_dereference | `kernel_field_write`, `lock_release`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:per_cpu`, `native_effect:rcu`, `native_effect:unknown`, `per_cpu` |
| `vms_gather_munmap_vmas` | load/native_kfunc_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate`, `reference_count` |
| `wait_consider_task` | load/store_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:rcu`, `native_effect:reference_count`, `per_cpu`, `rcu`, `rcu_pointer_load_candidate`, `reference_count` |
| `wait_for_space` | load/scalar_dereference | `loop_no_static_bound`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `per_cpu` |
| `wake_up_new_task` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `wakeup_preempt` | load/native_kfunc_permission | `indirect_call`, `kernel_field_write`, `native_effect:may_write`, `native_effect:unknown` |
| `wakeup_preempt_idle` | load/native_kfunc_permission | `native_effect:may_write`, `native_effect:unknown` |
| `woken_wake_function` | load/btf_argument_type_incomplete | `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown` |
| `workingset_activation` | load/atomic_at_verifier_log_end | `kernel_field_write`, `kernel_global_write`, `per_cpu`, `rcu` |
| `would_dump` | load/native_kfunc_permission | `kernel_field_write`, `loop_no_static_bound`, `native_effect:lock_acquire`, `native_effect:lock_release`, `native_effect:may_write`, `native_effect:unknown`, `pointer_traversal_candidate` |
| `wq_worker_running` | load/scalar_dereference | `kernel_field_write`, `kernel_global_write`, `per_cpu` |
| `wq_worker_sleeping` | load/scalar_dereference | `kernel_field_write`, `lock_acquire`, `lock_interrupt_state`, `lock_release`, `native_effect:lock_acquire`, `native_effect:lock_interrupt_state`, `native_effect:lock_release`, `native_effect:may_write` |
| `x64_setup_rt_frame` | codegen/<inline asm>:1:2: error: invalid register/token name | `kernel_field_write`, `native_effect:may_write`, `per_cpu`, `user_copy_candidate` |
| `xattr_resolve_name` | load/other_verifier_or_interleaved | `loop_no_static_bound`, `pointer_traversal_candidate` |
| `zap_other_threads` | load/store_at_verifier_log_end | `container_of_candidate`, `kernel_field_write`, `list_or_tree`, `loop_no_static_bound`, `native_effect:may_write`, `pointer_traversal_candidate` |

## Unmeasured current roots

`call_timer_fn`, `genius_detect`, `process_timeout`, `rcu_watching_snap_save`

No compiler/runtime rollout or new execution is claimed. Arena compat isolates, not verifies.

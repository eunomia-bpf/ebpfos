# Configured-image functions without IR bodies

Canonical BusyBox image: `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM 18.1.3.

The read-only C++ census covers all 497 missing bodies in the original 21,462-function M2 denominator. 66 have matching assembled-object source candidates. The table ranks each body by the number of original-IR image closures that reach it; counts overlap. Inline-assembly callers are reported separately because M2's headline graph does not include those edges. Intrinsic memory operations also do not add ordinary C call edges.

374 names are Linux static-call module-assembly entries emitted by `kernel/arch/x86/include/asm/static_call.h` (`STATIC_CALL_TRAMP_PREFIX` in `kernel/include/linux/static_call_types.h`). They dominate the ranking. The missing-body set therefore is not a set of 497 `.S` implementations. Their runtime-selected targets remain obligations; decoding the boot-time jump does not resolve a mutable static call.

The persistent canonical `vmlinux` has changed. Code and special sections below come from the ELF extracted from the original pinned `image.bzImage`, with addresses and exact extents from its saved LLD map. The stripped ELF has no symbol table. Ordinary object input uses ELF symbols and relocations. Source attribution compares every non-relocation byte and exact symbol size with the image; a candidate that differs is retained as unconfirmed. It is never used as an image replacement.

Rows without an object or IR-alias source remain explicitly unresolved. `module asm` in the source column identifies the static-call macro family, not its originating translation unit. An IR alias is reported separately from an assembly body. No source filename or ABI is inferred from an entry name.

Section records use the x86 Linux layouts: 14-byte `alt_instr`, 12-byte `exception_table_entry`, and 16-byte `jump_entry`, with each signed relative address based on its own field. The configured jump table is empty. The opcode histogram describes the original pre-boot bytes, including unreachable instructions and padding inside symbol extents; it does not claim that alternatives have been applied. Full records, caller constraints and blocked root names are in raw JSON.

Decode results: 496 complete symbol extents, 0 decoding failures, 1 missing sized extents (`ftrace_ops_list_func`, zero-size in the saved map).

Raw: `results/p-asm-files-20261007/` (`census.json`, `objects.tsv`, extracted `image.elf`, build/census/extraction logs). Tool: `tools/componentizer/plan/asm_file_census.cpp`; shared decoder: `asm_object.h`.

No KVM execution or stock admission is established by this read-only measurement. The closure-complete headline remains **70/21,462 (0.3262%)**; no unavailable-body barrier is removed.

| Function | Original closures blocked | Inline callers | Source / attribution | Bytes | Caller ABI | Sections | MC opcodes (count) |
| --- | ---: | ---: | --- | ---: | --- | --- | --- |
| `__SCT__tp_func_contention_begin` | 12110 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_contention_end` | 12110 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cap_capable` | 11678 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_ipi_send_cpu` | 11211 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_wake_idle_without_ipi` | 11124 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_csd_queue_cpu` | 11093 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__apic_call_send_IPI_self` | 11080 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__apic_call_wait_icr_idle` | 11080 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_sched_set_need_resched_tp` | 11009 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_migrate_task` | 10985 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_softirq_raise` | 10981 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_wakeup` | 10979 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_console` | 10978 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_waking` | 10977 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_write_msr` | 8894 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_workqueue_activate_work` | 8876 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_read_msr` | 8861 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_workqueue_queue_work` | 8858 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_csd_function_entry` | 8831 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_csd_function_exit` | 8831 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_ma_read` | 8790 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_timer_cancel` | 8774 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_timer_start` | 8766 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_hrtimer_start` | 8725 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_hrtimer_cancel` | 8717 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_notifier_run` | 8687 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_update_nr_running_tp` | 8687 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_dl_replenish_tp` | 8680 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i8) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_ipi_send_cpumask` | 8677 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_dl_throttle_tp` | 8676 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i8) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_kthread_work_queue_work` | 8675 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_stat_runtime` | 8673 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_dl_update_tp` | 8672 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i8) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_inode_set_ctime_to_ts` | 8663 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pelt_cfs_tp` | 8663 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pelt_se_tp` | 8662 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_tlb_flush` | 8661 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_ctime_ns_xchg` | 8660 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_ctime_xchg_skip` | 8660 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_dirty_inode` | 8659 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_dirty_inode_enqueue` | 8659 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_dirty_inode_start` | 8659 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_mark_inode_dirty` | 8659 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_set_state_tp` | 8657 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_global_dirty_state` | 8656 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mmap_lock_released` | 8655 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_percpu_free_percpu` | 8653 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_util_est_se_tp` | 8650 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_timer_init` | 8650 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pelt_dl_tp` | 8649 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pelt_rt_tp` | 8649 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_page_pcpu_drain` | 8648 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mmap_lock_acquire_returned` | 8646 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i1, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mmap_lock_start_locking` | 8645 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_kmem_cache_alloc` | 8644 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_cpu_capacity_tp` | 8644 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_bdi_dirty_ratelimit` | 8643 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_free_vmap_area_noflush` | 8643 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_rcu_utilization` | 8643 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_lazytime` | 8643 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `copy_mc_enhanced_fast_string` | 8643 | 0 | arch/x86/lib/copy_mc_64.S | 15 | i64 (ptr, ptr, i32) | __ex_table | MOV64rr:3, MOVSB:1, RET64:2, XOR32rr:1 |
| `__SCT__tp_func_mm_shrink_slab_end` | 8642 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32, i64, i64, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_shrink_slab_start` | 8642 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i64, i64, i64, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_kswapd_clear_hopeless` | 8642 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_rss_stat` | 8642 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_page_alloc_zone_locked` | 8641 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_wakeup_kswapd` | 8641 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_wake_background` | 8641 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_balance_dirty_pages` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i64, i64, i64, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_folio_wait_writeback` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_kfree` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_kmalloc` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr, i64, i64, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_kmem_cache_free` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mark_victim` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_filemap_add_to_page_cache` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_filemap_delete_from_page_cache` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_page_alloc` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_page_alloc_extfrag` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_page_free` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_page_free_batched` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_direct_reclaim_begin` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_direct_reclaim_end` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_lru_isolate` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i64, i64, i64, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_throttled` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_write_folio` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_purge_vmap_area_lazy` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_rcu_stall_warning` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_reclaim_retry_zone` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i64, i64, i64, i32, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_entry_tp` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_exit_tp` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_switch` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i1, ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_signal_generate` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_single_inode` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_single_inode_start` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_write_inode` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_write_inode_start` | 8640 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_lru_shrink_active` | 8639 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, i64, i64, i64, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_lru_shrink_inactive` | 8639 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, i64, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__switch_to_asm` | 8639 | 0 | arch/x86/entry/entry_64.S | 70 | ptr (ptr, ptr) | .altinstructions | JMP_1:1, JMP_4:1, MOV64mr:1, MOV64rm:1, NOOP:29, POP64r:6, PUSH64r:6 |
| `__SCT__tp_func_alloc_vmap_area` | 2189 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i64, i64, i64, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_percpu_create_chunk` | 1092 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_percpu_alloc_percpu` | 1086 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i1, i1, i64, i64, ptr, i32, ptr, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_percpu_alloc_percpu_fail` | 1086 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i1, i1, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_devres_log` | 545 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_hrtimer_setup` | 367 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_calculate_totalreserve_pages` | 359 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `blake2s_compress_avx512` | 355 | 0 | lib/crypto/x86/blake2s-core.S | 368 | void (ptr, ptr, i64, i32) | none observed | ADD64ri8:2, DEC64r:1, DEC8r:1, JCC_4:2, JMP_1:1, LEA64r:1, MOV8ri:1, NOOPL:1, NOOPW:2, RET64:1, VEXTRACTI128rr:2, VMOVDI2PDIrr:1, VMOVDQAYrr_REV:2, VMOVDQArm:2, VMOVDQArr:2, VMOVDQArr_REV:1, VMOVDQUYrm:2, VMOVDQUmr:2, VMOVDQUrm:3, VMOVPQI2QImr:1, VPADDDrr:12, VPADDQrr:1, VPERMI2DZ256rr:2, VPMOVZXBDYrm:2, VPRORDZ128ri:8, VPSHUFDri:6, VPTERNLOGDZ128rri:2, VPXORrr:9, VZEROUPPER:1 |
| `blake2s_compress_ssse3` | 355 | 0 | lib/crypto/x86/blake2s-core.S | 576 | void (ptr, ptr, i64, i32) | none observed | ADD64ri8:2, CMP64rr:1, DEC64r:1, JCC_4:2, JMP_1:1, LEA64r:2, MOVDI2PDIrm:16, MOVDI2PDIrr:1, MOVDQArm:3, MOVDQArr:7, MOVDQUmr:2, MOVDQUrm:3, MOVPQI2QImr:1, MOVZX32rm8:16, NOOPL:1, NOOPW:1, PADDDrr:12, PADDQrr:1, PORrr:4, PSHUFBrr:4, PSHUFDri:6, PSLLDri:4, PSRLDri:4, PUNPCKLDQrr:8, PUNPCKLQDQrr:4, PXORrm:1, PXORrr:12, RET64:1 |
| `__SCT__tp_func_mm_setup_per_zone_lowmem_reserve` | 354 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_ma_write` | 257 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_ma_op` | 254 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_wait_task` | 225 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_kthread_stop` | 190 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_kthread_stop_ret` | 190 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_exit_mmap` | 174 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_pi_setprio` | 142 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cpuhp_enter` | 112 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cpuhp_exit` | 112 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cpuhp_multi_enter` | 111 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__apic_call_read` | 104 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `asm_load_gs_index` | 81 | 0 | arch/x86/entry/entry_64.S | 28 | void (i16) | .altinstructions, __ex_table | JMP_1:1, MOV32sr:2, NOOP:10, RET64:1, SWAPGS:3, XOR32rr:1 |
| `__SCT__tp_func_vm_unmapped_area` | 79 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_notifier_register` | 78 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_fpu_regs_activated` | 77 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_fpu_regs_deactivated` | 72 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_fpu_dropped` | 70 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_notifier_unregister` | 66 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__apic_call_write` | 64 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (i32, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_cpu_frequency` | 59 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__apic_call_eoi` | 48 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_pm_qos_update_target` | 48 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_process_exit` | 48 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__sha256_blocks_x86` | 46 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_thermal_zone_trip` | 42 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_thermal_temperature` | 40 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_fill_mg_cmtime` | 38 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_signal_deliver` | 38 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__bpf_arch_pred_flush` | 32 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_queue` | 26 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_free` | 25 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_fpu_copy_dst` | 25 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cpu_frequency_limits` | 24 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_softirq_entry` | 24 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_softirq_exit` | 24 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_task_newtask` | 23 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_page_cache_ra_unbounded` | 19 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_handler_entry` | 18 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_handler_exit` | 18 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cpu_idle` | 17 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_wakeup_new` | 17 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_rdpmc` | 16 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_process_fork` | 16 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_update` | 14 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i64 (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__amd_pstate_update_perf` | 13 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i8, i8, i8, i8, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_amd_pstate_cppc_req2` | 13 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i8, i1, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cpu_idle_miss` | 13 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_initcall_finish` | 13 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_initcall_start` | 13 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_free_moved` | 13 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_set_period` | 13 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_file_check_and_advance_wb_err` | 12 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_initcall_level` | 12 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_process_exec` | 12 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_config` | 11 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_page_cache_ra_order` | 10 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_process_wait` | 10 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_idle` | 10 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_assign_system` | 9 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_swiotlb_bounced` | 9 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_task_rename` | 9 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_workqueue_execute_end` | 9 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_workqueue_execute_start` | 9 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_drain_pebs` | 9 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `ibt_selftest` | 9 | 0 | arch/x86/kernel/ibt_selftest.S | 9 | i32 () | none observed | JMP64r:1, LEA64r:1 |
| `__SCT__intel_pmu_update_topdown_event` | 8 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i64 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_page_cache_sync_ra` | 8 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_update` | 8 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__amd_pmu_test_overflow` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i1 (i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_free` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i64, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_emulate_vsyscall` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_alloc` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_nmi_handler` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_page_cache_async_ra` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pstate_sample` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32, i64, i64, i64, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_spurious_apic_entry` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_spurious_apic_exit` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_fpu_after_save` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_fpu_before_save` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_pebs_enable_all` | 7 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_hrtimer_expire_entry` | 6 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_hrtimer_expire_exit` | 6 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_online` | 6 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_setup_per_zone_wmarks` | 6 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sb_clear_inode_writeback` | 6 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_alloc` | 6 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i1, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_sb_inodes_requeue` | 6 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `int3_selftest_asm` | 6 | 0 | unresolved | 6 | void (ptr) | none observed | INT3:1, NOOP:4, RET64:1 |
| `__SCT__apic_call_send_IPI` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (i32, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_amd_pstate_perf` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i8, i8, i8, i64, i64, i64, i64, i32, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_cdev_update` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_alloc_managed` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_offline` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_remove_managed` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_reserve` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_filemap_get_pages` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_dl_server_stop_tp` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i8) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_clear` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_bdi_register` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_dirty_folio` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_queue_io` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_fpu_xstate_check_failed` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_limit_period` | 5 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__amd_pstate_set_epp` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i8) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__apic_call_send_IPI_allbutself` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__apic_call_send_IPI_mask` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_amd_pstate_epp_perf` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i8, i8, i8, i8, i1, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_call_function_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_call_function_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_call_function_single_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_call_function_single_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_alloc` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i64, i32, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_map_phys` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64, i64, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_map_sg` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32, i32, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_map_sg_err` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32, i32, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_unmap_phys` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_error_apic_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_error_apic_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_error_report_end` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_assign` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_remove_reserved` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_work_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_work_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_local_timer_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_local_timer_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_oom_score_adj_update` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_reschedule_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_reschedule_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sb_mark_inode_writeback` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sys_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_task_prctl_unknown` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, i64, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_tasklet_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_tasklet_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_thermal_apic_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_thermal_apic_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_alloc_managed` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_reserve` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_platform_ipi_entry` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_x86_platform_ipi_exit` | 4 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__amd_pstate_cppc_enable` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__apic_call_send_IPI_mask_allbutself` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__fgraph_func` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_alarmtimer_cancel` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_alarmtimer_start` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_bpf_trace_printk` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_irq_matrix_reserve_managed` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_page_fault_kernel` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_page_fault_user` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_percpu_destroy_chunk` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pm_qos_add_request` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pm_qos_remove_request` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pm_qos_update_request` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_dl_server_start_tp` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i8) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_prepare_exec` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_util_est_cfs_tp` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sys_enter` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_timer_expire_entry` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_timer_expire_exit` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_teardown` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i1, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_start` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_wait` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_written` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_disable` | 3 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `copy_to_nontemporal` | 3 | 0 | arch/x86/lib/copy_user_uncached_64.S | 327 | i64 (ptr, ptr, i64) | __ex_table | ADD64ri8:14, CMP32ri8:5, DEC32r:2, INC64r:2, JCC_1:11, JCC_4:2, JMP_1:1, JMP_4:2, MOV16mr:2, MOV16rm:2, MOV32rm:3, MOV32rr:3, MOV64rm:9, MOV8mr:2, MOV8rm:2, MOVNTI_64mr:9, MOVNTImr:3, NOOP:1, RET64:3, SFENCE:2, SUB32ri8:15, TEST32rr:1, TEST8ri:7 |
| `csum_partial_copy_generic` | 3 | 0 | arch/x86/lib/csum-copy_64.S | 467 | i32 (ptr, ptr, i32) | __ex_table | ADC32rr:4, ADC64rr:11, ADD32rr:2, ADD64ri8:1, ADD64rr:3, AND32ri8:2, CLC:3, CMP32ri8:1, DEC32r:3, JCC_1:9, JCC_4:4, JMP_1:2, JMP_4:3, LEA64r:13, MOV16mr:2, MOV16rm:2, MOV32mr:1, MOV32ri:2, MOV32rm:1, MOV32rr:5, MOV64mr:14, MOV64rm:14, MOV64rr:1, MOV8mr:2, MOV8rm:2, NOOP:1, NOOPL:2, NOOPW:2, PREFETCHT0:1, RET64:1, ROL32ri:1, ROR64r1:1, SHL32ri:1, SHR32r1:1, SHR32ri:1, SHR64ri:2, SUB64ri8:3, TEST64rr:1, TEST8ri:5, XOR32rr:5 |
| `__SCT__amd_pstate_init_perf` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_alarmtimer_fired` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_alloc_pages` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i64, i32, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_alloc_sgt` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i32, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_alloc_sgt_err` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i64, i32, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_free_pages` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i64, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_free_sgt` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_sync_sg_for_cpu` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_sync_sg_for_device` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_sync_single_for_cpu` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_sync_single_for_device` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dma_unmap_sg` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32, i32, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_filemap_set_wb_err` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_filemap_fault` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_filemap_map_pages` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_lru_activate` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_lru_insertion` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_kswapd_reclaim_fail` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_reclaim_pages` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i64, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pm_qos_update_flags` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_kthread_work_execute_end` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_kthread_work_execute_start` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_process_free` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_set_migration_pte` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_activate` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i1, i1, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_deactivate` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i1, i1, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_reserve_managed` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_vector_setup` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i1, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_wake_reaper` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_wbc_writepage` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_pages_written` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_enable` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_pebs_disable_all` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_put_event_constraints` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_schedule_events` | 2 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `asm_acpi_mp_play_dead` | 2 | 0 | arch/x86/kernel/acpi/madt_playdead.S | 18 | void (i64, i64) | none observed | AND64ri32:1, JMP64r:1, MOV64cr:2, MOV64rc:1 |
| `rdmsr_safe_regs` | 2 | 0 | arch/x86/lib/msr-reg.S | 78 | i32 (ptr) | __ex_table | ENDBR64:1, JMP_1:1, MOV32mr:7, MOV32ri:1, MOV32rm:7, MOV32rr:1, MOV64rr:1, POP64r:2, PUSH64r:2, RDMSR:1, RET64:1, XOR32rr:1 |
| `wrmsr_safe_regs` | 2 | 0 | arch/x86/lib/msr-reg.S | 78 | i32 (ptr) | __ex_table | ENDBR64:1, JMP_1:1, MOV32mr:7, MOV32ri:1, MOV32rm:7, MOV32rr:1, MOV64rr:1, POP64r:2, PUSH64r:2, RET64:1, WRMSR:1, XOR32rr:1 |
| `__SCT__amd_pmu_branch_add` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__amd_pmu_branch_del` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__amd_pmu_branch_hw_config` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__amd_pmu_branch_reset` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__amd_pstate_get_epp` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i8 (ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__apic_call_icr_read` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i64 () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__apic_call_icr_write` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (i32, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__apic_call_send_IPI_all` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__fgraph_retfunc` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__intel_pmu_disable_event_ext` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__intel_pmu_enable_acr_event` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__intel_pmu_enable_event_ext` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__intel_pmu_set_topdown_event_period` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__perf_snapshot_branch_stack` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_finish_task_reaping` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_kswapd_sleep` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_kswapd_wake` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_skip_task_reaping` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_start_task_reaping` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_writeback_exec` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_add` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_assign` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_commit_scheduling` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, i32, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_del` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_disable_all` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_enable_all` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_filter` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, i32, ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_get_event_constraints` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | ptr (ptr, i32, ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_guest_get_msrs` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | ptr (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_handle_irq` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_late_setup` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_pebs_disable` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_pebs_enable` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_read` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_sched_task` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr, ptr, i1) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_start_scheduling` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__x86_pmu_stop_scheduling` | 1 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__memcpy` | 1 | 0 | arch/x86/lib/memcpy_64.S | 15 | ptr (ptr, ptr, i64) | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:2, MOVSB:1, RET64:1 |
| `__pi_startup_64_load_idt` | 1 | 0 | unresolved | 92 | void (ptr) | none observed | ADD64ri8:1, ENDBR64:1, JCC_1:1, LEA64r:1, LIDT64m:1, MOV16mi:1, MOV16mr:2, MOV32mi:2, MOV32mr:1, MOV32rr:1, MOV64mr:1, MOV64rr:1, RET64:1, SHR32ri:1, SHR64ri:1, SUB64ri8:1, TEST64rr:1 |
| `copy_page` | 1 | 0 | arch/x86/lib/copy_page_64.S | 15 | void (ptr, ptr) | .altinstructions | ENDBR64:1, JMP_1:1, MOV32ri:1, MOVSQ:1, RET64:1 |
| `sha256_ni_finup2x` | 1 | 0 | lib/crypto/x86/sha256-ni-asm.S | 2391 | void (ptr, ptr, ptr, i32, ptr, ptr) | none observed | ADD32ri8:1, ADD32rr:1, ADD64ri8:2, AND32ri8:1, AND64ri8:1, BSWAP64r:1, CMP32ri8:2, JCC_1:1, JCC_4:5, JMP_1:3, JMP_4:2, LEA64r:2, MOV32ri:6, MOV32rr:1, MOV64mr:1, MOV64rm:1, MOV64rr:2, MOV64toPQIrr:1, MOVDI2PDIrr:2, MOVDQAmr:20, MOVDQArm:25, MOVDQArr:81, MOVDQUmr:12, MOVDQUrm:38, PADDDrm:4, PADDDrr:56, PALIGNRrri:24, POP64r:2, PSHUFBrr:12, PSHUFDri:38, PSLLDQri:1, PUNPCKHQDQrr:3, PUNPCKLQDQrr:3, PUSH64r:2, PXORrr:6, RET64:1, ROR64ri:1, SHA256MSG1rr:24, SHA256MSG2rr:24, SHA256RNDS2rr:64, SHL64ri:1, SUB32ri8:2, SUB32rr:1, SUB64ri32:1, SUB64ri8:1, SUB64rr:4, XOR32rr:1 |
| `sha256_ni_transform` | 1 | 0 | lib/crypto/x86/sha256-ni-asm.S | 761 | void (ptr, ptr, i64) | none observed | ADD64ri8:1, ADD64rr:1, CMP64rr:1, JCC_4:1, LEA64r:1, MOVDQArm:17, MOVDQArr:16, MOVDQUmr:2, MOVDQUrm:6, PADDDrr:30, PALIGNRrri:12, PSHUFBrr:4, PSHUFDri:4, PUNPCKHQDQrr:18, PUNPCKLQDQrr:2, RET64:1, SHA256MSG1rr:12, SHA256MSG2rr:12, SHA256RNDS2rr:32, SHL64ri:1 |
| `sha256_transform_avx` | 1 | 0 | lib/crypto/x86/sha256-avx-asm.S | 3236 | void (ptr, ptr, i64) | none observed | ADD32rm:32, ADD32rr:120, ADD64ri8:3, ADD64rr:1, AND32rr:72, AND64ri8:1, CMP64rm:1, JCC_4:3, LEA64r:1, MOV32mr:8, MOV32rm:8, MOV32rr:120, MOV64mr:2, MOV64ri32:2, MOV64rm:1, MOV64rr:2, NOOPL:1, OR32rr:48, POP64r:6, PUSH64r:6, RET64:1, SHL64ri:1, SHLD32rri8:144, SUB64ri8:3, VMOVDQAmr:6, VMOVDQArm:3, VMOVDQArr:2, VMOVDQUrm:4, VPADDDrm:6, VPADDDrr:16, VPALIGNRrri:8, VPORrr:4, VPSHUFBrr:12, VPSHUFDri:8, VPSLLDri:8, VPSRLDri:20, VPSRLQri:16, VPXORrr:28, XOR32rr:144 |
| `sha256_transform_rorx` | 1 | 0 | lib/crypto/x86/sha256-avx2-asm.S | 4343 | void (ptr, ptr, i64) | none observed | ADD32rm:48, ADD32rr:192, ADD64ri32:1, ADD64ri8:4, AND32rr:96, AND64ri8:1, CMP64ri32:3, CMP64rm:2, CMP64rr:1, JCC_1:1, JCC_4:6, JMP_1:1, JMP_4:1, LEA64r:7, MOV32mr:16, MOV32rm:16, MOV32rr:96, MOV64mr:4, MOV64rm:4, MOV64rr:2, NOOP:1, NOOPL:1, OR32rr:64, POP64r:6, PUSH64r:6, RET64:1, RORX32ri:192, SHL64ri:1, SUB64ri32:1, VMOVDQAYmr:6, VMOVDQAYrm:6, VMOVDQAYrr:2, VMOVDQUYrm:4, VMOVDQUrm:4, VPADDDYrm:6, VPADDDYrr:16, VPALIGNRYrri:8, VPERM2I128rr:4, VPORYrr:4, VPSHUFBYrr:12, VPSHUFBrr:4, VPSHUFDYri:8, VPSLLDYri:8, VPSRLDYri:20, VPSRLQYri:16, VPXORYrr:28, VZEROUPPER:1, XOR32rr:192, XOR64rr:2 |
| `sha256_transform_ssse3` | 1 | 0 | lib/crypto/x86/sha256-ssse3-asm.S | 3328 | void (ptr, ptr, i64) | none observed | ADD32rm:32, ADD32rr:120, ADD64ri8:3, ADD64rr:1, AND32rr:72, AND64ri8:1, CMP64rm:1, JCC_4:3, LEA64r:1, MOV32mr:8, MOV32rm:8, MOV32rr:120, MOV64mr:2, MOV64ri32:2, MOV64rm:1, MOV64rr:2, MOVDQAmr:6, MOVDQArm:7, MOVDQArr:42, MOVDQUrm:4, NOOP:1, NOOPW:1, OR32rr:48, PADDDrm:2, PADDDrr:20, PALIGNRrri:8, POP64r:6, PORrr:4, PSHUFBrr:12, PSHUFDri:8, PSLLDri:8, PSRLDri:20, PSRLQri:16, PUSH64r:6, PXORrr:28, RET64:1, ROR32ri:144, SHL64ri:1, SUB64ri8:3, XOR32rr:144 |
| `write_ibpb` | 1 | 6 | arch/x86/entry/entry.S | 47 | void (); ={rsp},{rsp},~{rax},~{rcx},~{rdx},~{memory},~{dirflag},~{fpsr},~{flags} | .altinstructions | JMP_1:1, MOV32ri:1, MOV32rm:1, NOOP:29, RET64:1, WRMSR:1, XOR32rr:1 |
| `__SCT__apic_call_native_eoi` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void () | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__apic_call_wakeup_secondary_cpu` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (i32, i64, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__apic_call_wakeup_secondary_cpu_64` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (i32, i64, i32) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__SCT__tp_func_bpf_xdp_link_attach_failed` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dev_pm_qos_add_request` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dev_pm_qos_remove_request` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_dev_pm_qos_update_request` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_guest_halt_poll_ns` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i1, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_hrtimer_rearm` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_itimer_expire` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_itimer_state` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, ptr, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mem_connect` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mem_disconnect` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_migrate_pages` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i64, i64, i64, i64, i64, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_migrate_pages_start` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_node_reclaim_begin` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_mm_vmscan_node_reclaim_end` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pci_hp_event` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pcie_link_event` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pcie_ltssm_state_transition` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pelt_hw_tp` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_pelt_irq_tp` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_remove_migration_pte` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i64, i64, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_compute_energy_tp` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i64, i64, i64) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_sched_overutilized_tp` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_suspend_resume` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i1) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_timer_base_idle` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i1, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_wakeup_source_activate` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_wakeup_source_deactivate` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_xdp_bulk_tx` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_xdp_cpumap_enqueue` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_xdp_cpumap_kthread` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, i32, i32, i32, i32, ptr) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_xdp_devmap_xmit` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_xdp_exception` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_xdp_redirect` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__tp_func_xdp_redirect_err` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | i32 (ptr, ptr, ptr, ptr, i32, i32, i32, i32) | none observed | JMP_4:1, UD1Lr:1 |
| `__SCT__x86_pmu_pebs_aliases` | 0 | 0 | arch/x86/include/asm/static_call.h (module asm; unit unresolved) | 8 | void (ptr) | none observed | INT3:1, NOOP:3, RET64:1, UD1Lr:1 |
| `__WARN_trap` | 0 | 0 | arch/x86/entry/entry.S | 6 | void (ptr, ...) | none observed | RET64:1, UD1Qm:1 |
| `__clear_pages_unrolled` | 0 | 6 | arch/x86/lib/clear_page_64.S | 58 | ={cx},={di},={rsp},{ax},0,1,{rsp},~{cc},~{memory},~{dirflag},~{fpsr},~{flags} | none observed | DEC64r:1, ENDBR64:1, JCC_1:1, LEA64r:1, MOV64mr:8, NOOP:1, NOOPL:1, RET64:1, SHR64ri:1 |
| `__fentry__` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 1 | void () | none observed | RET64:1 |
| `__get_user_1` | 0 | 0 | arch/x86/lib/getuser.S | 29 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV64ri:1, MOVZX32rm8:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_2` | 0 | 0 | arch/x86/lib/getuser.S | 29 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV64ri:1, MOVZX32rm16:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_4` | 0 | 0 | arch/x86/lib/getuser.S | 28 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV32rm:1, MOV64ri:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_8` | 0 | 0 | arch/x86/lib/getuser.S | 29 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | CMOV64rr:1, CMP64rr:1, MOV64ri:1, MOV64rm:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_1` | 0 | 0 | arch/x86/lib/getuser.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOVZX32rm8:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_2` | 0 | 0 | arch/x86/lib/getuser.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOVZX32rm16:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_4` | 0 | 0 | arch/x86/lib/getuser.S | 14 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV32rm:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__get_user_nocheck_8` | 0 | 0 | arch/x86/lib/getuser.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64rm:1, NOOP:9, RET64:1, XOR32rr:1 |
| `__memmove` | 0 | 0 | arch/x86/lib/memmove_64.S | 425 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ADD64ri8:2, ADD64rr:3, CLD:1, CMP64ri32:2, CMP64ri8:7, CMP64rr:2, CMP8rr:2, ENDBR64:1, JCC_1:13, JCC_4:2, JMP_1:4, JMP_4:3, LEA64r:7, MOV16mr:2, MOV16rm:2, MOV32mr:2, MOV32rm:2, MOV64mr:16, MOV64rm:16, MOV64rr:5, MOV8mr:1, MOV8rm:1, MOVSQ:2, NOOP:7, NOOPL:2, NOOPW:2, RET64:1, SHR64ri:2, STD:1, SUB64ri8:4, SUB64rr:2 |
| `__memset` | 0 | 0 | arch/x86/lib/memset_64.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:3, MOV8rr:1, RET64:1, STOSB:1 |
| `__pi___startup_64` | 0 | 0 | unresolved | 711 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ADD32ri:1, ADD32rr:1, ADD64i32:1, ADD64mr:5, ADD64ri8:2, ADD64rr:2, AND32i32:2, AND32ri:5, AND32rr:2, AND8mi:2, BT32ri8:3, CDQE:1, CMOV32rr:3, CMP32ri:2, CMP64i32:1, CMP64ri32:1, CMP64rr:3, DEC32r:1, DEC64r:1, DIV32m:2, ENDBR64:3, INC32r:5, INC64r:2, JCC_1:14, JMP_1:5, JMP_4:1, LEA64_32r:5, LEA64r:12, MOV32mi:5, MOV32ri:5, MOV32rr:3, MOV64mr:12, MOV64rc:1, MOV64ri32:2, MOV64rm:1, MOV64rr:11, MOV8rm:4, MOVSX64rr32:6, NEG32r:1, OR64ri8:1, POP64r:3, PUSH64r:3, RET64:1, SHL64ri:1, SHR32ri:2, SHR64rCL:5, SHR64ri:4, SUB32rr:2, SUB64rr:3, TEST32ri:1, TEST32rr:3, TEST64rr:1, TEST8ri:1, XOR32rr:7 |
| `__pi_memcpy` | 0 | 0 | arch/x86/lib/memcpy_64.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:2, MOVSB:1, RET64:1 |
| `__pi_memset` | 0 | 0 | arch/x86/lib/memset_64.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:3, MOV8rr:1, RET64:1, STOSB:1 |
| `__pi_startup_64_setup_gdt_idt` | 0 | 0 | unresolved | 70 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD64ri8:1, ENDBR64:1, LEA64r:2, LGDT64m:1, LIDT64m:1, MOV16mi:2, MOV32ri:1, MOV32sr:3, MOV64mr:2, RET64:1, SUB64ri8:1 |
| `__put_user_1` | 0 | 0 | arch/x86/lib/putuser.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64rr:1, MOV8mr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_2` | 0 | 0 | arch/x86/lib/putuser.S | 22 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV16mr:1, MOV64rr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_4` | 0 | 0 | arch/x86/lib/putuser.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV32mr:1, MOV64rr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_8` | 0 | 0 | arch/x86/lib/putuser.S | 22 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64mr:1, MOV64rr:1, NOOP:6, OR64rr:1, RET64:1, SAR64ri:1, XOR32rr:1 |
| `__put_user_nocheck_1` | 0 | 0 | arch/x86/lib/putuser.S | 11 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV8mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__put_user_nocheck_2` | 0 | 0 | arch/x86/lib/putuser.S | 12 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV16mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__put_user_nocheck_4` | 0 | 0 | arch/x86/lib/putuser.S | 11 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV32mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__put_user_nocheck_8` | 0 | 0 | arch/x86/lib/putuser.S | 12 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions, __ex_table | MOV64mr:1, NOOP:6, RET64:1, XOR32rr:1 |
| `__static_call_return` | 0 | 0 | unresolved | 2 | void () | none observed | INT3:1, RET64:1 |
| `__sw_hweight32` | 0 | 10 | arch/x86/lib/hweight.S | 56 | ={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | ADD32rr:2, AND32i32:2, AND32ri:2, IMUL32rri:1, MOV32rr:4, POP64r:1, PUSH64r:1, RET64:1, SHR32r1:1, SHR32ri:3, SUB32rr:1 |
| `__sw_hweight64` | 0 | 72 | arch/x86/lib/hweight.S | 94 | ={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | ADD64rr:2, AND64rr:4, IMUL64rr:1, MOV64ri:4, MOV64rr:3, POP64r:2, PUSH64r:2, RET64:1, SHR64r1:1, SHR64ri:3, SUB64rr:1 |
| `arch_bpf_timed_may_goto` | 0 | 0 | arch/x86/net/bpf_timed_may_goto.S | 36 | i64 () | none observed | CALL64pcrel32:1, LEA64r:1, LEAVE64:1, MOV64rr:3, POP64r:6, PUSH64r:7, RET64:1 |
| `clear_bhb_loop` | 0 | 0 | arch/x86/entry/entry_64.S | 166 | void () | none observed | CALL64pcrel32:2, INT3:117, JCC_1:2, JMP_1:1, JMP_4:1, LFENCE:1, MOV32ri:2, MOV64rr:1, NOOP:1, POP64r:1, PUSH64r:1, RET64:3, SUB32ri8:2 |
| `compat_sys_epoll_pwait` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_epoll_pwait2` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_fadvise64_64` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_fanotify_mark` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_get_robust_list` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_getitimer` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_getsockopt` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_pgetevents` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_pgetevents_time64` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_setup` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_io_submit` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_ipc` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_kexec_load` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_keyctl` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_mq_getsetattr` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_mq_notify` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_mq_open` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_msgctl` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_msgrcv` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_msgsnd` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_old_msgctl` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_old_semctl` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_old_shmctl` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_open_by_handle_at` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_ppoll_time32` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_process_vm_readv` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_process_vm_writev` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_pselect6_time32` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recv` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvfrom` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvmmsg_time32` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvmmsg_time64` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_recvmsg` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_rt_sigtimedwait_time32` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_s390_ipc` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_semctl` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_sendmmsg` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_sendmsg` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_set_robust_list` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_setitimer` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_setsockopt` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_shmat` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_shmctl` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_signalfd` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_signalfd4` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_socketcall` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `compat_sys_timer_create` | 0 | 0 | unresolved | 17 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, MOV64ri32:1, NOOPL:1, RET64:1 |
| `copy_page_regs` | 0 | 0 | arch/x86/lib/copy_page_64.S | 216 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD64ri8:1, DEC32r:1, DEC64r:1, JCC_1:2, LEA64r:4, MOV32ri:2, MOV64mr:18, MOV64rm:18, NOOPL:1, NOOPW:2, PREFETCHT0:1, RET64:1, SUB64ri8:1 |
| `cpu_show_ghostwrite` | 0 | 0 | drivers/base/cpu.c (IR alias) | 27 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | CALL64pcrel32:1, CDQE:1, ENDBR64:1, MOV64ri32:1, MOV64rr:1, NOOPL:1, RET64:1 |
| `ftrace_caller` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 195 | void () | none observed | ADD64ri32:1, CALL64pcrel32:1, LEA64r:2, MOV64mi32:2, MOV64mr:11, MOV64rm:12, MOV64rr:1, RET64:1, SUB64ri32:1, SUB64ri8:1 |
| `ftrace_ops_list_func` | 0 | 0 | unresolved | ? | void (i64, i64, ptr, ptr) | none observed | no sized linker-map symbol |
| `ftrace_regs_caller` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 477 | void () | .altinstructions | ADD64ri32:3, ADD64ri8:1, AND64ri8:1, CALL64pcrel32:2, INT3:1, JCC_1:2, LEA64r:2, MOV64mi32:1, MOV64mr:26, MOV64ri32:2, MOV64rm:38, MOV64rr:1, NOOP:1, POPF64:3, PUSHF64:1, RET64:3, SUB64ri32:1, SUB64ri8:1, TEST64rr:1, TEST8i8:1 |
| `ftrace_stub` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 5 | void (i64, i64, ptr, ptr) | none observed | ENDBR64:1, RET64:1 |
| `ftrace_stub_direct_tramp` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 1 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | RET64:1 |
| `ftrace_stub_graph` | 0 | 0 | arch/x86/kernel/ftrace_64.S | 5 | void (ptr, ptr, ptr) | none observed | ENDBR64:1, RET64:1 |
| `int3_selftest_callee` | 0 | 0 | unresolved | 7 | void (ptr) | none observed | MOV32mi:1, RET64:1 |
| `memcpy` | 0 | 0 | arch/x86/lib/memcpy_64.S | 15 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:2, MOVSB:1, RET64:1 |
| `memcpy_orig` | 0 | 0 | arch/x86/lib/memcpy_64.S | 271 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD32ri8:2, ADD64rr:2, CMP32ri8:3, CMP64ri8:1, CMP8rr:1, JCC_1:9, JMP_1:1, LEA64r:4, MOV32mr:2, MOV32rm:2, MOV64mr:14, MOV64rm:14, MOV64rr:1, MOV8mr:3, MOVZX32rm8:1, MOVZX64rm8:2, NOOP:2, NOOPL:1, NOOPW:2, RET64:4, SUB32ri8:1, SUB64ri8:4, SUB64rr:2 |
| `memmove` | 0 | 0 | arch/x86/lib/memmove_64.S | 425 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ADD64ri8:2, ADD64rr:3, CLD:1, CMP64ri32:2, CMP64ri8:7, CMP64rr:2, CMP8rr:2, ENDBR64:1, JCC_1:13, JCC_4:2, JMP_1:4, JMP_4:3, LEA64r:7, MOV16mr:2, MOV16rm:2, MOV32mr:2, MOV32rm:2, MOV64mr:16, MOV64rm:16, MOV64rr:5, MOV8mr:1, MOV8rm:1, MOVSQ:2, NOOP:7, NOOPL:2, NOOPW:2, RET64:1, SHR64ri:2, STD:1, SUB64ri8:4, SUB64rr:2 |
| `memset` | 0 | 0 | arch/x86/lib/memset_64.S | 21 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | .altinstructions | ENDBR64:1, JMP_1:1, MOV64rr:3, MOV8rr:1, RET64:1, STOSB:1 |
| `memset_orig` | 0 | 0 | arch/x86/lib/memset_64.S | 172 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD64rr:1, AND32ri8:3, CMP64ri8:1, DEC32r:2, DEC64r:1, IMUL64rr:1, JCC_1:8, JMP_4:1, LEA64r:3, MOV32rr:2, MOV64mr:10, MOV64ri:1, MOV64ri32:1, MOV64rr:3, MOV8mr:1, MOVZX32rr8:1, NOOPL:1, NOOPW:2, RET64:1, SHR32ri:1, SHR64ri:1, SUB64rr:2 |
| `native_save_fl` | 0 | 0 | arch/x86/kernel/irqflags.S | 7 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ENDBR64:1, POP64r:1, PUSHF64:1, RET64:1 |
| `nop_func` | 0 | 0 | unresolved | 5 | void () | none observed | ENDBR64:1, RET64:1 |
| `preempt_schedule_notrace_thunk` | 0 | 462 | arch/x86/entry/thunk.S | 37 | ={rsp},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | CALL64pcrel32:1, MOV64rr:1, POP64r:10, PUSH64r:10, RET64:1 |
| `preempt_schedule_thunk` | 0 | 812 | arch/x86/entry/thunk.S | 37 | ={rsp},{rsp},~{dirflag},~{fpsr},~{flags} | none observed | CALL64pcrel32:1, MOV64rr:1, POP64r:10, PUSH64r:10, RET64:1 |
| `rep_movs_alternative` | 0 | 156 | arch/x86/lib/copy_user_64.S | 113 | ={cx},={di},={si},={rsp},0,1,2,{rsp},~{memory},~{rax},~{dirflag},~{fpsr},~{flags} | .altinstructions, __ex_table | ADD64ri8:2, ADD64rr:2, AND32ri8:1, AND64ri8:1, CMP32ri8:2, CMP64ri8:1, DEC64r:1, INC64r:2, JCC_1:7, JMP_1:3, LEA64r:2, MOV32rr:1, MOV64mr:2, MOV64rm:2, MOV64rr:1, MOV8mr:1, MOV8rm:1, MOVSQ:1, NOOP:1, RET64:3, SHR64ri:1, SUB32ri8:1, SUB64rr:2, TEST32rr:2 |
| `rep_stos_alternative` | 0 | 9 | arch/x86/lib/clear_page_64.S | 103 | ={cx},={di},={rsp},{ax},0,1,{rsp},~{dirflag},~{fpsr},~{flags} | __ex_table | ADD64ri8:2, CMP32ri8:3, CMP64ri8:2, DEC64r:1, INC64r:1, JCC_1:9, JMP_1:1, MOV64mr:9, MOV8mr:1, NOOPL:1, RET64:2, SUB32ri8:1, SUB64ri8:1, TEST32rr:2 |
| `sched_clock_noinstr` | 0 | 0 | arch/x86/kernel/tsc.c (IR alias) | 126 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | ADD64rr:1, AND32ri8:1, CMOV64rr:1, CMP32mi8:1, CMP32rr:1, ENDBR64:1, IMUL64rmi32:1, JCC_1:2, JMP_1:1, MOV32rm:4, MOV32rr:2, MOV64ri:1, MOV64rm:1, MOV64rr:2, MUL64r:1, OR64rr:1, RDTSC:1, RET64:1, SHL32ri:1, SHL64ri:1, SHR64rCL:1, SHRD64rrCL:1, TEST8ri:1 |
| `sev_verify_cbit` | 0 | 0 | arch/x86/kernel/head_64.S | 4 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | MOV64rr:1, RET64:1 |
| `this_cpu_cmpxchg16b_emu` | 0 | 0 | arch/x86/lib/cmpxchg16b_emu.S | 45 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | AND32mi8:1, CLI:1, CMP64rm:2, JCC_1:2, MOV64mr:2, MOV64rm:2, OR32mi8:1, POPF64:2, PUSHF64:1, RET64:2 |
| `verify_cpu` | 0 | 0 | arch/x86/boot/compressed/head_64.S<br>arch/x86/kernel/head_64.S | 241 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | AND32i32:1, AND32ri:4, BTR32ri8:2, CMP32i32:1, CMP32ri:7, CMP32ri8:3, CPUID:6, JCC_1:15, JCC_4:1, JMP_1:2, MOV16ri:1, MOV32ri:9, MOV32rr:1, POPF64:3, PUSH64i8:1, PUSHF64:1, RDMSR:2, RET64:2, SHR32ri:2, TEST16rr:1, WRMSR:2, XOR16rr:2, XOR32ri:2, XOR32rr:1 |
| `warn_thunk_thunk` | 0 | 0 | arch/x86/entry/entry.S | 37 | no observed IR caller ABI; entry/address-only/assembly calls unresolved | none observed | CALL64pcrel32:1, MOV64rr:1, POP64r:10, PUSH64r:10, RET64:1 |

Entry/context-switch obligations remain P7/P8 work: saved architectural state and stack types, IRQ/NMI/task/boot context, exception delivery, return-to-user state and one-opcode KOperations for privileged instructions. An unsupported instruction or context remains a compile error/open problem; this census supplies no native fallback.

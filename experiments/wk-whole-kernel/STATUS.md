# Whole-image batch

Last completed run: compiled **14310/20,965**; own-body admitted **2016/20,965**; closure-complete **1857/20,965**. All-eBPF boot/BusyBox untested.

First full run on this IR/BTF/guest image; no comparable prior delta.

Canonical LLVM 18.1.3 IR; stock verifier on L1 image SHA256 `cdf312f582dd` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9749 | P/U/V/SC (callees) | possible write: 1746 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3033, register constraint {ax}: 234, register constraint {cx}: 188, invalid operand: 137, flag constraint {@cc..}: 54, other register constraint: 48) | 3718 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___migrate_enable` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 607 | V | field write: 178 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe` |
| codegen: unimplemented opcode | 348 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| codegen: unsupported argument ABI | 262 | V | possible write: 39 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| verifier stopped at memory store without diagnostic | 242 | U | field write: 111 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| dependency binding unresolved | 137 | SC | none: 38 | `__ftrace_hash_rec_update`, `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly` |
| pointer_provenance: # invalid mem access 'scalar' | 137 | V | none: 46 | `__absent_pages_in_range`, `__bitmap_shift_right`, `__device_links_queue_sync_state` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 132 | V | none: 37 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 84 | V | none: 14 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| verifier_limit: The sequence of # jumps is too complex. | 73 | U | none: 21 | `__bitmap_equal`, `__bitmap_intersects`, `__bitmap_or_equal` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 71 | V | none: 24 | `__x64_sys_ni_syscall`, `acpi_duplicate_processor_id`, `acpi_get_entry_length` |
| memory_bounds: access beyond BTF type bounds | 55 | V | none: 15 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__range_it_augment_rotate` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 52 | V | none: 21 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| codegen: LLVM ERROR: Named registers not implemented for this target | 49 | P | global write, unknown loop bound, per CPU…: 3 | `__bpf_local_storage_insert_cache`, `__flush_work`, `__htab_lru_percpu_map_update_elem` |
| loop_bound: infinite loop detected at insn # | 49 | U | unknown loop bound: 20 | `__dequeue_entity`, `__printk_cpu_sync_wait`, `_find_next_and_bit` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 49 | V | per CPU: 20 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| codegen: aggregate returns are not supported | 36 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |
| codegen: only small returns supported | 35 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 9392 (not compiled, P); `__ebpfos_bound_apic_call_read` 9374 (unavailable body or binding, SC); `copy_from_kernel_nofault` 9373 (not compiled, P); `_prb_read_valid` 9371 (not compiled, P); `ktime_get_with_offset` 9369 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `ftrace_stub` 11; `rcu_sr_normal_gp_cleanup_work` 11.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T091942Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Independent saved-log audit: 14,513 distinct KVM loads in 114 archives; named admissions and 1,492 first-body failures match the tables. Closure reproduced in three graph passes; cause and blocking-callee rankings match. 154 failed whole loads retained successful global checks. Evidence: `whole-run-audit.json.gz` alongside the table.

Canonical `b068d04e3e74` rerun `wk-20261008T093152Z` remains active: **13,756/20,965 compiled (+20; 29 gained, 9 lost)** versus its last full **13,736 / 1,759 / 1,648**. Load preparation continues; own-body and closure deltas pending. New compiler changes are queued for the next automatic snapshot. No delta crosses verifier images.

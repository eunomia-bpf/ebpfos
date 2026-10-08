# Whole-image batch

Last completed run: compiled **14288/20,965**; own-body admitted **1695/20,965**; closure-complete **1590/20,965**. All-eBPF boot/BusyBox untested.

First full run on this IR/BTF/guest image; no comparable prior delta.

Canonical LLVM 18.1.3 IR; stock verifier on L1 image SHA256 `61da9cee9f08` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9741 | P/U/V/SC (callees) | possible write: 1748 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3051, register constraint {ax}: 235, register constraint {cx}: 188, invalid operand: 137, register constraint q: 46, flag constraint {@cc..}: 46) | 3730 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___migrate_enable` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 913 | V | none: 359 | `FSE_initDState`, `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast_continue` |
| codegen: unimplemented opcode | 348 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| codegen: unsupported argument ABI | 262 | V | possible write: 39 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 237 | V | none: 94 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| no_diagnostic_store | 215 | U | field write: 97 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| dependency binding unresolved | 132 | SC | none: 38 | `__ftrace_hash_rec_update`, `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly` |
| pointer_provenance: # invalid mem access 'scalar' | 126 | V | none: 37 | `__absent_pages_in_range`, `__device_links_queue_sync_state`, `__init_page_from_nid` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 111 | V | none: 24 | `LZ4_decompress_fast`, `LZ4_decompress_fast_usingDict`, `LZ4_decompress_safe_usingDict` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 69 | V | none: 24 | `__x64_sys_ni_syscall`, `acpi_duplicate_processor_id`, `acpi_get_entry_length` |
| memory_bounds: access beyond BTF type bounds | 68 | V | none: 20 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__range_it_augment_rotate` |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 53 | V | global write, read only: 23 | `HUF_decompress4X1_usingDTable_internal_fast`, `__control_devkmsg`, `__show_smap` |
| codegen: LLVM ERROR: Named registers not implemented for this target | 49 | P | global write, unknown loop bound, per CPU…: 3 | `__bpf_local_storage_insert_cache`, `__flush_work`, `__htab_lru_percpu_map_update_elem` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 48 | V | per CPU: 19 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 46 | V | none: 18 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| codegen: aggregate returns are not supported | 36 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |
| codegen: only small returns supported | 35 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |
| other: # type=scalar expected=fp | 31 | V | none: 7 | `__btf_type_int_is_regular`, `__get_pfnblock_flags_mask`, `__power_supply_is_supplied_by` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 9381 (not compiled, P); `delta_to_ns_safe` 9373 (not compiled, V); `__ebpfos_bound_apic_call_read` 9366 (unavailable body or binding, SC); `copy_from_kernel_nofault` 9365 (not compiled, P); `_prb_read_valid` 9363 (not compiled, P). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `ftrace_stub` 11; `rcu_sr_normal_gp_cleanup_work` 11.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T060838Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed compiler/KVM logs. Completed runs discard load objects/units; only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

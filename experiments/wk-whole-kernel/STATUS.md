# Whole-image batch

Last completed run: compiled **13736/20,965**; own-body admitted **1759/20,965**; closure-complete **1648/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +468, admitted +284, closure_complete +231.

This run also repairs measurement: Stock log level 2 retains earlier successful global checks; ordinary BPF sections let libbpf link native init/function/data sections. Source bodies and prototypes are unchanged. Admission changes include this repair, not just compiler rules.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9200 | P/U/V/SC (callees) | possible write: 1748 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3571, register constraint {ax}: 233, flag constraint {@cc..}: 177, register constraint {cx}: 175, invalid operand: 122, register constraint q: 45) | 4340 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___d_drop` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 595 | V | none: 269 | `FSE_initDState`, `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast_continue` |
| no_diagnostic_store | 361 | U | field write: 177 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| codegen: unimplemented opcode | 348 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| codegen: unsupported argument ABI | 254 | V | possible write: 39 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 240 | V | none: 94 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| pointer_provenance: # invalid mem access 'scalar' | 134 | V | none: 42 | `__absent_pages_in_range`, `__device_links_queue_sync_state`, `__get_type_size` |
| dependency binding unresolved | 132 | SC | none: 38 | `__ftrace_hash_rec_update`, `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly` |
| memory_bounds: access beyond BTF type bounds | 96 | V | none: 28 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__range_it_augment_rotate` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 82 | V | none: 21 | `LZ4_decompress_fast`, `LZ4_decompress_fast_usingDict`, `LZ4_decompress_safe_usingDict` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 70 | V | none: 24 | `__x64_sys_ni_syscall`, `acpi_duplicate_processor_id`, `acpi_get_entry_length` |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 56 | V | global write, read only: 23 | `HUF_decompress4X1_usingDTable_internal_fast`, `__control_devkmsg`, `__show_smap` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 49 | V | none: 18 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 49 | V | per CPU: 19 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| codegen: aggregate returns are not supported | 35 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |
| codegen: only small returns supported | 35 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |
| other: # type=scalar expected=fp | 29 | V | none: 7 | `__btf_type_int_is_regular`, `__get_pfnblock_flags_mask`, `__power_supply_is_supplied_by` |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 28 | V | none: 6 | `acpi_dev_uid_to_integer`, `acpi_os_name_setup`, `acpi_ut_strlwr` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8804 (not compiled, P); `delta_to_ns_safe` 8796 (not compiled, V); `__ebpfos_bound_apic_call_read` 8789 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8788 (not compiled, P); `_prb_read_valid` 8786 (not compiled, P). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `ftrace_stub` 11; `rcu_sr_normal_gp_cleanup_work` 11.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T055751Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed compiler/KVM logs. Completed runs discard load objects/units; only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Raw-log audit: 13,908 distinct KVM loads; named admissions, first failures, closure and blocker rankings agree with the compressed evidence (`whole-run-audit.json.gz`). All three deltas are gains with no lost functions.

Fresh canonical `wk-20261008T093152Z` is running with newer compiler sources; the watcher remains active.

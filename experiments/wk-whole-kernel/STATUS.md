# Whole-image batch

Last completed run: compiled **13268/20,965**; own-body admitted **1475/20,965**; closure-complete **1417/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +311, admitted +31, closure_complete +23.

This run also repairs measurement: Unknown scalar inputs and nobuiltin retain the real measurement call (old memcmp entry: two instructions); source function bodies and prototypes are unchanged. Admission changes include this repair, not just compiler rules.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Stock log level 1 discards earlier successful checks; missing named verdicts remain unmeasured.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 8755 | P/U/V/SC (callees) | possible write: 1679 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3618, register constraint {ax}: 233, register constraint {cx}: 177, flag constraint {@cc..}: 174, invalid operand: 122, register constraint q: 44) | 4386 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___d_drop` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 748 | V | none: 272 | `FSE_initDState`, `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast_continue` |
| codegen: BPF stack limit exceeded | 430 | U | possible write: 73 | `HUF_decompress4X2_usingDTable_internal_fast`, `__add_used_map`, `__auxiliary_device_add` |
| codegen: unimplemented opcode | 348 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| elf_section: function or data section cannot be linked by libbpf | 331 | V | none: 112 | `__absent_pages_in_range`, `__alt_reloc_selftest`, `__e820__mapped_all` |
| no_diagnostic_store | 281 | U | field write: 172 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 270 | V | none: 112 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| codegen: unsupported argument ABI | 261 | V | possible write: 39 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| dependency binding unresolved | 127 | SC | none: 38 | `__ftrace_hash_rec_update`, `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly` |
| pointer_provenance: # invalid mem access 'scalar' | 92 | V | none: 33 | `__device_links_queue_sync_state`, `__tick_broadcast_oneshot_control`, `acpi_data_get_property` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 91 | V | none: 20 | `LZ4_decompress_fast`, `LZ4_decompress_fast_usingDict`, `LZ4_decompress_safe_usingDict` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 67 | V | none: 24 | `__probestub_cap_capable`, `__probestub_xdp_devmap_xmit`, `__probestub_xdp_redirect` |
| memory_bounds: access beyond BTF type bounds | 64 | V | none: 27 | `__anon_vma_interval_tree_augment_rotate`, `__range_it_augment_rotate`, `__thermal_thresholds_cmp` |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 59 | V | global write, read only: 20 | `HUF_decompress4X1_usingDTable_internal_fast`, `__control_devkmsg`, `acpi_enforce_resources_setup` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 47 | V | none: 17 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 36 | V | per CPU: 17 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| codegen: aggregate returns are not supported | 35 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |
| codegen: only small returns supported | 35 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8348 (not compiled, P); `delta_to_ns_safe` 8340 (not compiled, V); `__ebpfos_bound_apic_call_read` 8333 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8332 (not compiled, P); `_prb_read_valid` 8330 (not compiled, P). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `ftrace_stub` 11; `rcu_sr_normal_gp_cleanup_work` 11.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T042115Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed compiler/KVM logs. Completed runs discard load objects/units; only two full raw directories remain. Extern regrouping preserves admission and closure counts.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Active canonical `wk-20261008T055751Z`: all bodies attempted; **13,736/20,965 originals compiled (+468)** and **202/318 auxiliaries compiled**. Load preparation: 13,600/21,283 entries complete, with 6 workers (compiler/KVM 16); image parsers share 8 host slots across batches. Compiler-only snapshot: stack limit 17 (−413), inline assembly 4,340 (−46), unimplemented opcode 348 (unchanged). Resumes keep the saved pass recipe; new compiler rules queued. Own-body/closure delta pending stock KVM (log level 2, ordinary BPF sections).

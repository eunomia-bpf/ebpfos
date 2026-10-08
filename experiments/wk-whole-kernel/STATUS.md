# Whole-image batch

Compiled **12902/20,965**; own-body admitted **1445/20,965**; closure-complete **1377/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run: compiled -876, admitted +390, closure_complete +389.

This run also repairs measurement: Root first in LLVM function order; retain own global success before a real callee failure. Admission changes include this repair, not just compiler rules.

Saved-log attribution correction in this same run: admitted -3, closure_complete -3; no new compiler run.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Legacy BTF source names can collide between distinct IR bodies; ambiguous saved verdicts are withheld. The active run uses distinct measurement names.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 8268 | P/U/V/SC (callees) | possible write: 1535 | `FSE_readNCount`, `FSE_readNCount_body_bmi2`, `HUF_decompress1X1_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 2998, flag constraint {@cc..}: 943, register constraint {ax}: 223, register constraint {cx}: 176, invalid operand: 116, register constraint q: 50) | 4522 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___d_drop` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| codegen: unsupported argument ABI | 708 | V | possible write: 223 | `HUF_readStats`, `HUF_readStats_body_bmi2`, `HUF_readStats_wksp` |
| unresolved_symbol: callee bodies or call bindings unavailable for this load | 682 | SC | none: 253 | `__absent_pages_in_range`, `__alt_reloc_selftest`, `__bpf_arch_ibpb` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 554 | V | none: 233 | `FSE_initDState`, `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast_continue` |
| no_diagnostic_store | 345 | U | field write: 169 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| codegen: unimplemented opcode | 340 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 249 | V | none: 108 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| pointer_provenance: # invalid mem access 'scalar' | 98 | V | none: 35 | `__device_links_queue_sync_state`, `__pause_named_trigger`, `__tick_broadcast_oneshot_control` |
| codegen: unsupported LLVM opcode | 90 | U | possible write: 28 | `SEQ_printf`, `__btf_verifier_log`, `__dev_probe_failed` |
| memory_bounds: access beyond BTF type bounds | 86 | V | none: 24 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__range_it_augment_rotate` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 78 | V | none: 20 | `LZ4_decompress_fast`, `LZ4_decompress_fast_usingDict`, `LZ4_decompress_safe_usingDict` |
| codegen: unsupported dynamic stack allocation | 71 | U | free, possible write, per CPU: 12 | `FSE_decompress_wksp_bmi2`, `FSE_decompress_wksp_body_bmi2`, `FSE_readNCount_bmi2` |
| codegen: LLVM ERROR: Named registers not implemented for this target | 65 | P | none: 10 | `__bitmap_weight`, `__bitmap_weight_and`, `__bitmap_weight_andnot` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 65 | V | none: 29 | `__probestub_cap_capable`, `__probestub_xdp_devmap_xmit`, `__probestub_xdp_redirect` |
| other: Caller passes invalid args into func## ('<symbol>') | 51 | V | global write, read only: 20 | `HUF_decompress4X1_usingDTable_internal_fast`, `__control_devkmsg`, `__show_smap` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 41 | V | none: 16 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 41 | V | per CPU: 19 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| codegen: only small returns supported | 36 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |

Blocking callees ranked by compiled functions blocked (overlapping sets): `native_sched_clock` 7888 (not compiled, P); `sched_clock` 7880 (not compiled, P); `bpf_trace_run1` 7710 (not compiled, SC); `bpf_trace_run2` 7709 (not compiled, SC); `bpf_trace_run3` 7700 (not compiled, SC).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T014152Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed compiler/KVM logs. Completed runs discard load objects/units; only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

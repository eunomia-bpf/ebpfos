# Whole-image batch

Last completed `wk-20261009T181325Z`: compiled **13,893/20,965**; own-body admitted **2,809/20,965**; closure-complete **2,584/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +3 (3 gained/0 lost); own-body admitted +75 (82 gained/7 lost); closure-complete +47 (48 gained/1 lost). No per-rule attribution.

Losses: `rcu_segcblist_advance` rejects at store PC34 without diagnostic (U); sole closure loss. Six bodies are unmeasured: `absent_pages_in_range`, `mark_ptr_or_null_reg` hit driver jump limits (U); `deferred_probe_timeout_setup`, `mount_param`, `rcu_expedited_store`, `rcu_normal_store` stop in drivers without diagnostic (V investigation). Both prior preparation losses are admitted again.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) | possible write: 1776 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| inline assembly: typed CPU/context storage binding required | 3609 | P | field write, possible write, unknown effects…: 288 | `___d_drop`, `___migrate_enable`, `___perf_sw_event` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P | none: 15 | `BUG_func`, `__apply_relocation`, `__bpf_map_area_alloc` |
| verifier_limit: The sequence of # jumps is too complex. | 195 | U | none: 52 | `__absent_pages_in_range`, `__acpi_release_global_lock`, `__bitmap_equal` |
| loop_bound: infinite loop detected at insn # | 183 | U | unknown loop bound: 53 | `__acpi_acquire_global_lock`, `__find_event_file`, `__genradix_iter_peek` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 172 | V | field write: 35 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| verifier stopped at memory store without diagnostic | 159 | U | field write: 33 | `ZSTD_copyDCtx`, `__bpf_list_del`, `__bpf_lru_node_move_to_free` |
| dependency binding unresolved | 139 | SC | none: 37 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P | user copy, user copy candidate: 19 | `__x64_sys_adjtimex`, `__x64_sys_capget`, `__x64_sys_copy_file_range` |
| pointer_provenance: # invalid mem access 'scalar' | 113 | V | none: 20 | `ZSTD_DDictHashSet_emplaceDDict`, `__device_links_queue_sync_state`, `__find_governor` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 111 | V | field write: 21 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| codegen: unimplemented opcode | 106 | U | possible write: 17 | `__devres_alloc_node`, `__kmalloc_cache_node_noprof`, `__kmalloc_cache_noprof` |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 98 | P | possible write, rcu, user copy candidate: 30 | `__rdmsr_on_cpu`, `__show_regs`, `__switch_to_xtra` |
| codegen: unsupported argument ABI | 91 | V | possible write: 10 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 76 | V | none: 34 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_andnot` |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 72 | P | field write, global write, possible write: 11 | `__fw_devlink_pickup_dangling_consumers`, `__oom_reap_task_mm`, `alps_set_abs_params_mt_common` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 70 | V | none: 8 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| inline assembly: Linux exception recovery (WRMSR, type 8) | 67 | P | possible write, rcu, user copy candidate: 16 | `__apply_microcode`, `__apply_microcode_amd`, `__intel_pmu_enable_all` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 63 | V | per CPU: 29 | `__futex_hash`, `acpi_get_processor_handle`, `acpi_map_cpuid` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8941 (not compiled, P); `__ebpfos_bound_apic_call_read` 8923 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8923 (not compiled, P); `_prb_read_valid` 8920 (not compiled, P); `ktime_get_with_offset` 8918 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261009T181325Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Audit: 115 archives/14,040 loads; four missing-record and six preparation retries completed. Named-body/graph audits agree; 227 failed loads retain named successes. Deltas: `results/wk-20261009T181325Z/function-delta.json.gz`. Active `wk-20261009T212020Z`: compiled 13,893/20,965 (delta 0); admission/closure pending; `__remove_hrtimer` nonnull ABI preparation failure. P9 cache integrated; whole-image single-rule timing pending. Two-function KVM cache control: cold 1.864s, unchanged 0.009s. Watcher PID 1720869; `python3 experiments/wk-whole-kernel/run.py --watch`.

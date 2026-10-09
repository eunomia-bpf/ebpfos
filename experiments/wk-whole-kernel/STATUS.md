# Whole-image batch

Last completed `wk-20261009T151459Z`: compiled **13,890/20,965**; own-body admitted **2,734/20,965**; closure-complete **2,537/20,965**. All-eBPF boot/BusyBox untested.

Delta versus `wk-20261009T121314Z` (same IR/BTF/guest): compiled **+91** (123 gained/32 lost); own-body **+17** (19 gained/2 lost); closure **+17** (17 gained/0 lost). Both admission losses, `proc_pid_arch_status` and `seq_put_decimal_ull`, fail non-null memory argument typing during load preparation (V); their bodies were not checked. No per-rule attribution.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9330 | P/U/V/SC (callees) | possible write: 1776 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| inline assembly: typed CPU/context storage binding required | 3609 | P | field write, possible write, unknown effects…: 288 | `___d_drop`, `___migrate_enable`, `___perf_sw_event` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P | none: 15 | `BUG_func`, `__apply_relocation`, `__bpf_map_area_alloc` |
| verifier_limit: The sequence of # jumps is too complex. | 189 | U | none: 52 | `__acpi_release_global_lock`, `__bitmap_equal`, `__bitmap_intersects` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 182 | V | field write: 36 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| loop_bound: infinite loop detected at insn # | 175 | U | unknown loop bound: 43 | `__acpi_acquire_global_lock`, `__find_event_file`, `__genradix_iter_peek` |
| verifier stopped at memory store without diagnostic | 165 | U | field write: 37 | `ZSTD_copyDCtx`, `__bpf_list_del`, `__bpf_lru_node_move_to_free` |
| pointer_provenance: # invalid mem access 'scalar' | 142 | V | none: 25 | `ZSTD_DDictHashSet_emplaceDDict`, `__absent_pages_in_range`, `__device_links_queue_sync_state` |
| dependency binding unresolved | 139 | SC | none: 37 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P | user copy, user copy candidate: 19 | `__x64_sys_adjtimex`, `__x64_sys_capget`, `__x64_sys_copy_file_range` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 114 | V | field write: 21 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| codegen: unimplemented opcode | 106 | U | possible write: 17 | `__devres_alloc_node`, `__kmalloc_cache_node_noprof`, `__kmalloc_cache_noprof` |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 98 | P | possible write, rcu, user copy candidate: 30 | `__rdmsr_on_cpu`, `__show_regs`, `__switch_to_xtra` |
| codegen: unsupported argument ABI | 94 | V | possible write: 10 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 94 | V | possible write: 34 | `ZSTD_initStaticDCtx`, `ZSTD_initStaticDStream`, `__dequeue_entity` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 79 | V | field write: 9 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 76 | V | none: 34 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_andnot` |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 72 | P | field write, global write, possible write: 11 | `__fw_devlink_pickup_dangling_consumers`, `__oom_reap_task_mm`, `alps_set_abs_params_mt_common` |
| inline assembly: Linux exception recovery (WRMSR, type 8) | 67 | P | possible write, rcu, user copy candidate: 16 | `__apply_microcode`, `__apply_microcode_amd`, `__intel_pmu_enable_all` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8938 (not compiled, P); `__ebpfos_bound_apic_call_read` 8920 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8920 (not compiled, P); `_prb_read_valid` 8917 (not compiled, P); `ktime_get_with_offset` 8915 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261009T151459Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Audit: 114 KVM archives, 14,005 complete loads; four missing records retried individually. Named-body and independent graph recomputation agree; 196 failed loads retain named successes. Raw named deltas: `results/wk-20261009T151459Z/function-delta.json.gz`.

Active `wk-20261009T181325Z`: **13,893/20,965 compiled**, **+3** versus the completed run, no losses: `bpf_mprog_attach`, `iget5_locked_rcu`, `ilookup5_nowait` (argument ABI). Own-body/closure pending; six-worker load preparation. Killed `parse_trust_cpu` also awaits same-compiler retry. Prior preparation failures `proc_pid_arch_status` and `seq_put_decimal_ull` now prepare; admissions pending. Compressed compiler delta: `results/wk-20261009T181325Z/compiler-function-delta.json.gz`. Watcher PID 1720869 reruns compiler changes. Command: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

# Whole-image batch

Last completed run: compiled **13585/20,965**; own-body admitted **2600/20,965**; closure-complete **2415/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +162, admitted +24, closure_complete +23.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9112 | P/U/V/SC (callees) | possible write: 1776 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3578, flag constraint {@cc..}: 331, invalid operand: 276, register constraint {ax}: 247, register constraint {cx}: 176, other register constraint: 38) | 4665 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `___d_drop`, `___migrate_enable` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| codegen: unimplemented opcode | 349 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 239 | V | none: 57 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| pointer_provenance: # invalid mem access 'scalar' | 196 | V | none: 37 | `ZSTD_DDictHashSet_emplaceDDict`, `__absent_pages_in_range`, `__bitmap_shift_right` |
| verifier stopped at memory store without diagnostic | 157 | U | field write: 33 | `ZSTD_copyDDictParameters`, `ZSTD_decompressBegin_usingDDict`, `__bpf_list_del` |
| dependency binding unresolved | 136 | SC | none: 37 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 132 | V | none: 27 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| verifier_limit: The sequence of # jumps is too complex. | 117 | U | none: 27 | `__acpi_release_global_lock`, `__bitmap_equal`, `__bitmap_intersects` |
| codegen: unsupported argument ABI | 96 | V | possible write: 12 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| loop_bound: infinite loop detected at insn # | 93 | U | unknown loop bound: 29 | `__acpi_acquire_global_lock`, `__genradix_iter_peek`, `__memblock_find_range_top_down` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 73 | V | none: 12 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 70 | V | none: 33 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_andnot` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 63 | V | per CPU: 30 | `acpi_cpc_valid`, `acpi_get_processor_handle`, `acpi_map_cpuid` |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 58 | V | possible write: 18 | `ZSTD_initStaticDCtx`, `ZSTD_initStaticDStream`, `__dequeue_entity` |
| memory_bounds: access beyond BTF type bounds | 54 | V | none: 11 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__find_event_file` |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 45 | V | none: 40 | `ERR_getErrorString`, `ZSTD_versionString`, `acpi_power_state_string` |
| verifier_limit: BPF program is too large. Processed # insn | 45 | U | none: 20 | `__bitmap_weight`, `__bitmap_weight_and`, `__bitmap_weight_andnot` |
| return_abi: At subprogram exit the register # is not a scalar value (untrusted_ptr_) | 44 | V | none: 29 | `__next_zones_zonelist`, `__pick_first_entity`, `__pick_last_entity` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8709 (not compiled, P); `__ebpfos_bound_apic_call_read` 8691 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8691 (not compiled, P); `_prb_read_valid` 8687 (not compiled, P); `ktime_get_with_offset` 8686 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261009T061904Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Compiler logs bundle after compilation; completed runs also bundle rows/link as ZIPs of original gzip members and discard load objects/units. Only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Audit: 13,735 complete KVM loads; five missing records retried. Raw named verdicts, first failures, closure and rankings match (`whole-run-audit.json.gz`). Gains/losses: compiled 162/0, own-body 24/0, closure 23/0. Retry failures preceded global checks; bodies remain unchecked. No per-rule attribution; owner differential tests required.

Active `wk-20261009T091650Z`: compiler-only **13572/20,965**, 18 gained/31 lost (net −13 versus completed run). Losses: assembly 26 (P), argument ABI 3 (V), stack limit 2 (U); none previously admitted. New V nonnull preparation failures include `mark_ptr_or_null_regs` and `page_cache_next_miss` (previously rejected). Admission/closure pending. Evidence: `compilation-coverage-audit.json.gz`, `compiler-delta-check.json.gz`, `load-preparation-checkpoint.json.gz`.

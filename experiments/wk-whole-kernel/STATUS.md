# Whole-image batch

Last completed run: compiled **13572/20,965**; own-body admitted **2676/20,965**; closure-complete **2492/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled -13, admitted +76, closure_complete +77.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Entries never run.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9110 | P/U/V/SC (callees) | possible write: 1778 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3610, flag constraint {@cc..}: 316, invalid operand: 271, register constraint {ax}: 247, register constraint {cx}: 176, other register constraint: 38) | 4677 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `___d_drop`, `___migrate_enable` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| codegen: unimplemented opcode | 349 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 179 | V | field write: 31 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| pointer_provenance: # invalid mem access 'scalar' | 177 | V | none: 31 | `ZSTD_DDictHashSet_emplaceDDict`, `__absent_pages_in_range`, `__bitmap_shift_right` |
| verifier_limit: The sequence of # jumps is too complex. | 150 | U | none: 36 | `__acpi_release_global_lock`, `__bitmap_equal`, `__bitmap_intersects` |
| verifier stopped at memory store without diagnostic | 144 | U | field write: 29 | `ZSTD_copyDDictParameters`, `ZSTD_decompressBegin_usingDDict`, `__bpf_list_del` |
| dependency binding unresolved | 137 | SC | none: 37 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| loop_bound: infinite loop detected at insn # | 128 | U | unknown loop bound: 34 | `__acpi_acquire_global_lock`, `__find_event_file`, `__genradix_iter_peek` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 125 | V | none: 25 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| codegen: unsupported argument ABI | 96 | V | possible write, unknown effects: 11 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 73 | V | none: 12 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 70 | V | none: 31 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_andnot` |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 68 | V | possible write: 18 | `ZSTD_initStaticDCtx`, `ZSTD_initStaticDStream`, `__dequeue_entity` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 64 | V | per CPU: 30 | `__futex_hash`, `acpi_cpc_valid`, `acpi_get_processor_handle` |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 51 | V | none: 43 | `ERR_getErrorString`, `ZSTD_versionString`, `acpi_device_hid` |
| verifier_limit: BPF program is too large. Processed # insn | 48 | U | none: 20 | `__bitmap_weight`, `__bitmap_weight_and`, `__bitmap_weight_andnot` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 43 | V | none: 16 | `acpi_duplicate_processor_id`, `acpi_get_entry_length`, `acpi_ps_get_arg` |
| memory_bounds: access beyond BTF type bounds | 39 | V | none: 9 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__rht_bucket_nested` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8699 (not compiled, P); `__ebpfos_bound_apic_call_read` 8681 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8681 (not compiled, P); `_prb_read_valid` 8677 (not compiled, P); `ktime_get_with_offset` 8676 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Cause, idiom and named-callee rankings: `results/wk-20261009T091650Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; one completed raw directory remains; prior `wk-20261009T061904Z` is unavailable.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Completed-run audit: 13,711 complete KVM loads; four missing records retried. Raw named verdicts, first failures, closure and rankings match (`whole-run-audit.json.gz`). Gains/losses: compiled 18/31, own-body 80/4, closure 77/0. Lost admissions remain unchecked: two unavailable dependencies, two entry complexity failures. No new rejection of a previously admitted body. No per-rule attribution; owner differential tests required.

Active `wk-20261009T121314Z`: compiled **13799/20,965** (**227 gained/0 lost**); KVM running. Partial: **2112** named admissions/72 batches; 18 formerly admitted bodies rejected (12 loops U, three pointers V, two stores U, one scalar V). Final admission/closure pending. Evidence: `partial-body-verdict-evidence.json.gz`.

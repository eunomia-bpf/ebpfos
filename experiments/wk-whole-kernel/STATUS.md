# Whole-image batch

Last completed run: compiled **13423/20,965**; own-body admitted **2576/20,965**; closure-complete **2392/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled -371, admitted +81, closure_complete +54.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is a named global success, retained when a later callee rejects the load. Real compiled callees are global; compiler-kept statics are checked in caller context. Missing dependencies and bodies not reached before failure remain unchecked; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 8975 | P/U/V/SC (callees) | possible write: 1771 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3548, flag constraint {@cc..}: 339, invalid operand: 289, register constraint {ax}: 245, register constraint {cx}: 169, other register constraint: 38) | 4647 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `___d_drop`, `___migrate_enable` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2158 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| codegen: unimplemented opcode | 349 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 238 | V | none: 57 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| pointer_provenance: # invalid mem access 'scalar' | 189 | V | none: 37 | `ZSTD_DDictHashSet_emplaceDDict`, `__absent_pages_in_range`, `__bitmap_shift_right` |
| verifier stopped at memory store without diagnostic | 168 | U | field write: 44 | `ZSTD_copyDDictParameters`, `ZSTD_decompressBegin_usingDDict`, `__bpf_list_del` |
| codegen: unsupported argument ABI | 161 | V | possible write: 19 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| dependency binding unresolved | 127 | SC | none: 36 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| optimize: LLVM ERROR: invalid source return type carrier | 126 | V | allocation, free, possible write…: 25 | `__get_user_pages`, `__getname_maybe_null`, `__kernfs_setattr` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 125 | V | none: 27 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| verifier_limit: The sequence of # jumps is too complex. | 115 | U | none: 27 | `__acpi_release_global_lock`, `__bitmap_equal`, `__bitmap_intersects` |
| loop_bound: infinite loop detected at insn # | 89 | U | unknown loop bound: 29 | `__acpi_acquire_global_lock`, `__genradix_iter_peek`, `__printk_cpu_sync_wait` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 75 | V | none: 12 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 69 | V | none: 32 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_complement` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 63 | V | per CPU: 30 | `acpi_cpc_valid`, `acpi_get_processor_handle`, `acpi_map_cpuid` |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 58 | V | possible write: 18 | `ZSTD_initStaticDCtx`, `ZSTD_initStaticDStream`, `__dequeue_entity` |
| memory_bounds: access beyond BTF type bounds | 54 | V | none: 11 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__find_event_file` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 45 | V | none: 16 | `acpi_duplicate_processor_id`, `acpi_get_entry_length`, `acpi_ps_get_opcode_name` |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 45 | V | none: 40 | `ERR_getErrorString`, `ZSTD_versionString`, `acpi_power_state_string` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8566 (not compiled, P); `__ebpfos_bound_apic_call_read` 8548 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8547 (not compiled, P); `_prb_read_valid` 8544 (not compiled, P); `ktime_get_with_offset` 8543 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P assembly (effects with U); SC bindings/CALLX. Closure-complete conjoins admissions over the graph, including auxiliaries; open edges block it. Compressed table, subprogram verdicts, logs and complete rankings: `results/wk-20261009T035116Z/`. Only two full raw runs remain; completed objects/units are deleted.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores; saved-result audit included).

Audit: 13,537 complete KVM loads; four missing records retried. Raw named verdicts, first failures, closure and rankings match (`whole-run-audit.json.gz`). Function delta: compiled 59 gained/430 lost; own-body 101/20; closure 72/18. Compiler losses: 360 P assembly, 70 V return-type carrier. Own-body losses: 19 P assembly; `sscanf` unchecked because `vsscanf` (P) did not compile. Saved-log regrouping removes body-name splits; gradients unchanged. No per-rule attribution; owner differential tests required.

Active `wk-20261009T061904Z`: compiled **13585/20,965**, 162 gained/0 lost (70 return-type carrier, 63 argument ABI, 29 assembly). KVM running: 13,735 load objects; 74 preparation failures (73 unchanged, one new auxiliary requiring a non-null object proof, V). Full own-body/closure pending. Compressed compiler delta and partial stock logs alongside that run.

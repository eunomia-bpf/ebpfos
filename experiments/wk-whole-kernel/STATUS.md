# Whole-image batch

Last completed run: compiled **13794/20,965**; own-body admitted **2495/20,965**; closure-complete **2338/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +33, admitted +113, closure_complete +110.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9229 | P/U/V/SC (callees) | possible write: 1753 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3572, register constraint {ax}: 233, register constraint {cx}: 178, flag constraint {@cc..}: 161, invalid operand: 120, other register constraint: 38) | 4325 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `___d_drop`, `___migrate_enable` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| codegen: unimplemented opcode | 348 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| codegen: unsupported argument ABI | 226 | V | possible write: 32 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| verifier stopped at memory store without diagnostic | 170 | U | field write: 53 | `ZSTD_copyDDictParameters`, `ZSTD_decompressBegin_usingDDict`, `__bpf_lru_node_move_to_free` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V | field write: 36 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| dependency binding unresolved | 133 | SC | none: 38 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| pointer_provenance: # invalid mem access 'scalar' | 130 | V | none: 31 | `ZSTD_DDictHashSet_emplaceDDict`, `__absent_pages_in_range`, `__bitmap_shift_right` |
| verifier_limit: The sequence of # jumps is too complex. | 111 | U | none: 27 | `__acpi_release_global_lock`, `__bitmap_equal`, `__bitmap_intersects` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 103 | V | field write: 21 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| loop_bound: infinite loop detected at insn # | 78 | U | unknown loop bound: 29 | `__acpi_acquire_global_lock`, `__printk_cpu_sync_wait`, `_find_next_and_bit` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 64 | V | none: 30 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_andnot` |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 62 | V | possible write: 18 | `ZSTD_initStaticDCtx`, `ZSTD_initStaticDStream`, `__dequeue_entity` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 57 | V | none: 10 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 55 | V | per CPU: 21 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 40 | V | none: 16 | `acpi_duplicate_processor_id`, `acpi_get_entry_length`, `bpf_mprog_pos_after` |
| verifier_limit: BPF program is too large. Processed # insn | 40 | U | none: 20 | `__bitmap_weight`, `__bitmap_weight_and`, `__bitmap_weight_andnot` |
| codegen: aggregate returns are not supported | 35 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |
| codegen: only small returns supported | 35 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8846 (not compiled, P); `__ebpfos_bound_apic_call_read` 8828 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8827 (not compiled, P); `_prb_read_valid` 8825 (not compiled, P); `ktime_get_with_offset` 8823 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261009T004617Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Raw logs stay compressed; only two full raw directories remain; completed load objects/units are deleted.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores; saved-result audit included).

Audit: 13,903 complete KVM loads; raw verdicts, compiler failures, closure/blocker ranks match (`whole-run-audit.json.gz`). Function delta (`function-delta.json.gz`): compiled 33 gained/0 lost; own-body 116/3; closure 112/2. Own-body losses: `freq_constraints_init`, `simple_offset_init` (U: stores); `stable_page_flags` (V: nonnull preparation, unchecked). No per-rule attribution; owner differential tests required.

Active `wk-20261009T035116Z`: compiled **13423/20,965**, 59 gained (all earlier argument ABI failures)/430 lost (−371). Losses: 360 inline assembly (P; includes 19 prior admissions/18 closures), 70 source return-type carrier (V). Preparation checkpoint: 6,298 load objects, 49 failures (all baseline failures); own-body/closure pending. Recovery/audit monitor active. Named delta: `results/wk-20261009T035116Z/compiler-function-delta.json.gz`.

# Whole-image batch

Last completed run: compiled **13758/20,965**; own-body admitted **2347/20,965**; closure-complete **2194/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +8, admitted +92, closure_complete +99.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9208 | P/U/V/SC (callees) | possible write: 1747 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3572, register constraint {ax}: 234, register constraint {cx}: 178, flag constraint {@cc..}: 161, invalid operand: 122, other register constraint: 38) | 4328 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___d_drop` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| codegen: unimplemented opcode | 348 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| codegen: unsupported argument ABI | 254 | V | possible write: 39 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| verifier stopped at memory store without diagnostic | 203 | U | field write: 79 | `ZSTD_copyDDictParameters`, `ZSTD_decompressBegin_usingDDict`, `__bpf_lru_node_move_to_free` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 188 | V | field write: 50 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| dependency binding unresolved | 133 | SC | none: 38 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| pointer_provenance: # invalid mem access 'scalar' | 123 | V | none: 32 | `ZSTD_DDictHashSet_emplaceDDict`, `__absent_pages_in_range`, `__bitmap_shift_right` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 121 | V | none: 29 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 112 | V | none: 64 | `__uuid_parse`, `__x64_sys_ni_syscall`, `acpi_duplicate_processor_id` |
| verifier_limit: The sequence of # jumps is too complex. | 99 | U | none: 24 | `__acpi_release_global_lock`, `__bitmap_equal`, `__bitmap_intersects` |
| loop_bound: infinite loop detected at insn # | 73 | U | unknown loop bound: 29 | `__acpi_acquire_global_lock`, `__dequeue_entity`, `__printk_cpu_sync_wait` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 58 | V | none: 10 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 55 | V | none: 21 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 52 | V | per CPU: 21 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 50 | V | possible write: 19 | `__ftrace_hash_rec_update`, `acpi_decode_space`, `acpi_dev_resource_address_space` |
| memory_bounds: access beyond BTF type bounds | 43 | V | none: 9 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__range_it_augment_rotate` |
| codegen: aggregate returns are not supported | 35 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |
| codegen: only small returns supported | 35 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8821 (not compiled, P); `__ebpfos_bound_apic_call_read` 8803 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8802 (not compiled, P); `_prb_read_valid` 8800 (not compiled, P); `ktime_get_with_offset` 8798 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T191144Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Audit: 13,889 KVM loads; named verdicts, compiler logs, closure and blocker rankings match (`whole-run-audit.json.gz`). Function delta (`function-delta.json.gz`): compiled 8 gained/0 lost; own-body 96 gained/4 lost; closure 99 gained/0 lost. Four losses are unchecked: three nonnull link-type errors; `mm_free_global_asid` entry BTF-size error (V; `admission-losses.json.gz`). No per-rule attribution; owner differential tests required.

Active `wk-20261008T215402Z`: **13,761/20,965 compiled (+3; no losses)**; **210/327 auxiliaries compiled**. Auxiliary loss `sha256_ni_transform`: stack limit, previously unadmitted. Compiler-only assembly 4,325 (P, −3); indirect calls 2,167 (SC), unimplemented opcode 348 (U), unchanged. Compressed table/delta saved; own-body/closure pending; stock KVM verification running.

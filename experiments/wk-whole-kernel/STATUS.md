# Whole-image batch

Last completed run: compiled **13756/20,965**; own-body admitted **2009/20,965**; closure-complete **1845/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +20, admitted +250, closure_complete +197.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9206 | P/U/V/SC (callees) | possible write: 1746 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3569, register constraint {ax}: 232, register constraint {cx}: 175, flag constraint {@cc..}: 171, invalid operand: 122, other register constraint: 38) | 4330 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___d_drop` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 408 | V | none: 158 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe` |
| verifier stopped at memory store without diagnostic | 384 | U | field write: 189 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| codegen: unimplemented opcode | 348 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| codegen: unsupported argument ABI | 254 | V | possible write: 39 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| pointer_provenance: # invalid mem access 'scalar' | 139 | V | none: 45 | `__absent_pages_in_range`, `__bitmap_shift_right`, `__device_links_queue_sync_state` |
| dependency binding unresolved | 137 | SC | none: 38 | `__ftrace_hash_rec_update`, `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 133 | V | none: 37 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| verifier_limit: The sequence of # jumps is too complex. | 73 | U | none: 21 | `__bitmap_equal`, `__bitmap_intersects`, `__bitmap_or_equal` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 72 | V | none: 24 | `__x64_sys_ni_syscall`, `acpi_duplicate_processor_id`, `acpi_get_entry_length` |
| memory_bounds: access beyond BTF type bounds | 67 | V | none: 18 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__range_it_augment_rotate` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 65 | V | none: 13 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 54 | V | none: 21 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 49 | V | per CPU: 20 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| loop_bound: infinite loop detected at insn # | 48 | U | unknown loop bound: 20 | `__dequeue_entity`, `__printk_cpu_sync_wait`, `_find_next_and_bit` |
| codegen: aggregate returns are not supported | 35 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |
| codegen: only small returns supported | 35 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 34 | V | read only: 7 | `__seq_puts`, `acpi_dev_uid_to_integer`, `acpi_info_matches_ids` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8819 (not compiled, P); `__ebpfos_bound_apic_call_read` 8801 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8800 (not compiled, P); `_prb_read_valid` 8798 (not compiled, P); `ktime_get_with_offset` 8796 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 13; `ftrace_stub` 11; `rcu_sr_normal_gp_cleanup_work` 11.

Assembly effect semantics also involve U; CALLX belongs to SC. Closure-complete conjoins admissions over the graph, including auxiliaries; open edges block it. Full rankings: `results/wk-20261008T093152Z/summary.json.gz`; compressed tables/verdicts/KVM logs alongside. Compiler logs, rows and link records are ZIP bundles of unchanged gzip members. Only two completed raw runs remain; objects/units/builds deleted.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Audit: 13,929 KVM loads; named admissions, first failures, compiler logs, closure and blocker rankings match (`whole-run-audit.json.gz`). Function delta (`function-delta.json.gz`): compiled 29 gained/9 lost; own-body 255 gained/5 lost; closure 198 gained/1 lost. Three admission losses are unmeasured after entry jump complexity; two are memory-type rejections (`super_s_dev_set`, `simple_xattr_space`). Closure loss: `super_s_dev_set`. No per-rule attribution; owners' differential tests required.

Active canonical `wk-20261008T151701Z`: all originals attempted; **13,750/20,965 compiled (−6; 1 gained, 7 lost)**; **202/319 auxiliaries compiled**. Compiler-only: assembly 4,336 (P, +6), indirect calls 2,167 (SC, unchanged), unimplemented opcode 348 (U, unchanged). Seven losses are assembly errors; none was admitted. Compressed table/delta/regressions saved; own-body/closure pending; watcher active.

Separate U paired image `eeb5abc77c15`, `wk-20261008T152148Z`: **14,408/2,016/1,857**; matched-image delta **+98/+0/+0**. Audited 14,614 KVM loads; no losses; admission/closure sets unchanged.

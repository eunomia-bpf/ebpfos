# Whole-image batch

Last completed run: compiled **13799/20,965**; own-body admitted **2717/20,965**; closure-complete **2520/20,965**. All-eBPF boot/BusyBox untested.

Delta versus `wk-20261009T091650Z` (same IR/BTF/guest): compiled **+227** (227 gained/0 lost), own-body **+41** (72/31), closure **+28** (49/21). Admission losses: 14 loop failures (U), 5 type failures (V), 2 memory-store stops without diagnostic (U); 10 verifier-limit stops without named body verdict (U). No per-rule attribution.

LLVM 18.1.3; canonical IR/BTF; stock Linux `2d3e88d9f` KVM, unchanged limits. Named global-body success counts despite later callee failure. Real callee bodies remain global; compiler-kept static helpers verify in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured; no placeholders. Test entries are never executed.

| Completed-run normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9289 | P/U/V/SC (callees) | possible write: 1778 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3650, register constraint {ax}: 240, flag constraint {@cc..}: 181, register constraint {cx}: 181, invalid operand: 139, other register constraint: 38) | 4448 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `___d_drop`, `___migrate_enable` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2166 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| codegen: unimplemented opcode | 349 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| verifier_limit: The sequence of # jumps is too complex. | 189 | U | none: 52 | `__acpi_release_global_lock`, `__bitmap_equal`, `__bitmap_intersects` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 181 | V | field write: 35 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| loop_bound: infinite loop detected at insn # | 174 | U | unknown loop bound: 43 | `__acpi_acquire_global_lock`, `__find_event_file`, `__genradix_iter_peek` |
| verifier stopped at memory store without diagnostic | 155 | U | field write: 32 | `ZSTD_copyDCtx`, `__bpf_list_del`, `__bpf_lru_node_move_to_free` |
| pointer_provenance: # invalid mem access 'scalar' | 149 | V | none: 30 | `ZSTD_DDictHashSet_emplaceDDict`, `__absent_pages_in_range`, `__device_links_queue_sync_state` |
| dependency binding unresolved | 139 | SC | none: 37 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 116 | V | field write: 21 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| codegen: unsupported argument ABI | 94 | V | possible write: 10 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 74 | V | none: 33 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_andnot` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 73 | V | field write: 9 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 64 | V | per CPU: 30 | `__futex_hash`, `acpi_cpc_valid`, `acpi_get_processor_handle` |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 59 | V | possible write: 16 | `ZSTD_initStaticDCtx`, `ZSTD_initStaticDStream`, `__dequeue_entity` |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 54 | V | none: 45 | `ERR_getErrorString`, `ZSTD_versionString`, `acpi_device_hid` |
| verifier_limit: BPF program is too large. Processed # insn | 52 | U | none: 21 | `__bitmap_weight`, `__bitmap_weight_and`, `__bitmap_weight_andnot` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 42 | V | none: 16 | `acpi_duplicate_processor_id`, `acpi_get_entry_length`, `acpi_ps_get_arg` |
| codegen: only small returns supported | 36 | V | field write, list or tree, lock acquire…: 7 | `__arg_track_join`, `__simple_unlink`, `adjust_scalar_min_max_vals` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8878 (not compiled, P); `__ebpfos_bound_apic_call_read` 8860 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8860 (not compiled, P); `_prb_read_valid` 8857 (not compiled, P); `ktime_get_with_offset` 8855 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full rankings: `results/wk-20261009T121314Z/summary.json.gz`; compressed per-function records/KVM logs alongside. Completed runs discard objects/units and retain compressed logs; only two completed raw runs remain.

Audit: 115 KVM archives, 13,947 complete loads; six incomplete records retried individually; 194 failed loads retain named successes. Raw-log audit agrees with independent recomputation. Named deltas: `results/wk-20261009T121314Z/function-delta.json.gz`.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores). `wk-20261009T151459Z`: **13,890/20,965 compiled (+91; 123 gained/32 lost)**; stock admission/closure pending, stock KVM verification active. Compiler failures: typed CPU/context assembly storage 3,609 (P with U); unresolved call targets 2,168 (SC); unimplemented opcode 106 (U); backend inline assembly 0 (earlier diagnostics). Preparation: previously admitted `proc_pid_arch_status` and `seq_put_decimal_ull` fail nonnull typing (V); own-body verdicts pending. Watcher PID 1720869 remains running.

# Whole-image batch

Compiled **12957/20,965**; own-body admitted **1444/20,965**; closure-complete **1394/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run: compiled +55, admitted -1, closure_complete +17.

This run also repairs measurement: Distinct BTF function names resolve the observed source-name collision; function bodies and prototypes are unchanged. Admission changes include this repair, not just compiler rules.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Stock log level 1 discards earlier successful checks; missing named verdicts remain unmeasured.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 8312 | P/U/V/SC (callees) | possible write: 1536 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3765, register constraint {ax}: 223, register constraint {cx}: 176, flag constraint {@cc..}: 173, invalid operand: 116, register constraint q: 49) | 4517 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___d_drop` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 737 | V | none: 266 | `FSE_initDState`, `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast_continue` |
| codegen: unsupported argument ABI | 727 | V | possible write: 227 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| unresolved_symbol: unresolved extern or call binding | 380 | SC | none: 149 | `__bpf_arch_ibpb`, `__ftrace_hash_rec_update`, `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4` |
| codegen: unimplemented opcode | 342 | U | field write, global write, list or tree…: 162 | `__devres_alloc_node`, `__get_wchan`, `__irq_work_queue_local` |
| elf_section: function or data section cannot be linked by libbpf | 303 | V | none: 104 | `__absent_pages_in_range`, `__alt_reloc_selftest`, `__e820__mapped_all` |
| no_diagnostic_store | 279 | U | field write: 171 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 263 | V | none: 108 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| codegen: unsupported LLVM opcode | 90 | U | possible write: 28 | `SEQ_printf`, `__btf_verifier_log`, `__dev_probe_failed` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 90 | V | none: 20 | `LZ4_decompress_fast`, `LZ4_decompress_fast_usingDict`, `LZ4_decompress_safe_usingDict` |
| pointer_provenance: # invalid mem access 'scalar' | 85 | V | none: 33 | `__device_links_queue_sync_state`, `__tick_broadcast_oneshot_control`, `acpi_data_get_property` |
| codegen: LLVM ERROR: Named registers not implemented for this target | 66 | P | none: 10 | `__bitmap_weight`, `__bitmap_weight_and`, `__bitmap_weight_andnot` |
| memory_bounds: access beyond BTF type bounds | 63 | V | none: 26 | `__anon_vma_interval_tree_augment_rotate`, `__range_it_augment_rotate`, `__thermal_thresholds_cmp` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 61 | V | none: 26 | `__probestub_cap_capable`, `__probestub_xdp_devmap_xmit`, `__probestub_xdp_redirect` |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 60 | V | global write, read only: 20 | `HUF_decompress4X1_usingDTable_internal_fast`, `__control_devkmsg`, `acpi_enforce_resources_setup` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 42 | V | none: 16 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 40 | V | per CPU: 19 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| codegen: aggregate returns are not supported | 35 | V | none: 26 | `ZSTD_dParam_getBounds`, `arg_merge_offsets`, `build_open_how` |

Blocking callees ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8070 (not compiled, P); `delay_halt_mwaitx` 8069 (not compiled, P); `delay_halt_tpause` 8069 (not compiled, P); `__ebpfos_bound_apic_call_read` 8068 (unavailable body or binding, SC); `delay_halt` 8068 (not compiled, P).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T030431Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed compiler/KVM logs. Completed runs discard load objects/units; only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

Active rerun `wk-20261008T042115Z`: **13,268/20,965 compiled (+311)**; admission/closure delta pending. KVM-tested measurement calls now retain libc-named bodies with unknown scalar inputs. All load preparation uses that driver. Compressed compilation checkpoint: `results/wk-20261008T042115Z/compile-phase.jsonl.gz`. Next full rerun will retain every stock global-check log and normalize native sections; canonical KVM controls passed.

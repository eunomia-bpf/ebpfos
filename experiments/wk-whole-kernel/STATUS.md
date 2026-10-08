# Whole-image batch

Compiled **13778/20,965**; own-body admitted **1056/20,965**; closure-complete **989/20,965**. All-eBPF boot/BusyBox untested.

Saved-log attribution correction in this same run: admitted +67, closure_complete +0; no new compiler run.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| unresolved_symbol: callee bodies or call bindings unavailable for this load | 9628 | SC | possible write: 1527 | `FSE_readNCount`, `IO_APIC_get_PCI_irq_vector`, `MP_bus_info` |
| codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3606, flag constraint {@cc..}: 1085, register constraint {ax}: 370, register constraint {cx}: 201, invalid operand: 157, register constraint q: 47) | 5481 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `ZSTD_initDCtx_internal`, `___d_drop` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 617 | V | none: 475 | `LZ4_decompress_fast_extDict`, `ZSTD_DDictHashSet_emplaceDDict`, `ZSTD_checkContinuity` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 542 | V | none: 231 | `FSE_initDState`, `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast_continue` |
| codegen: unimplemented opcode | 364 | U | field write, global write, list or tree…: 162 | `__devm_ioremap`, `__devres_alloc_node`, `__get_wchan` |
| no_diagnostic_store | 333 | U | field write: 161 | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| unresolved_indirect_call: CALLX opcode 8d | 276 | SC | indirect call: 191 | `ZSTD_DCtx_reset`, `ZSTD_freeDCtx`, `ZSTD_freeDDict` |
| codegen: unsupported LLVM opcode | 119 | U | possible write: 28 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| pointer_provenance: # invalid mem access 'scalar' | 84 | V | none: 27 | `__device_links_queue_sync_state`, `__pause_named_trigger`, `__tick_broadcast_oneshot_control` |
| memory_bounds: access beyond BTF type bounds | 82 | V | none: 20 | `__anon_vma_interval_tree_augment_rotate`, `__bpf_lru_list_rotate`, `__range_it_augment_rotate` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 75 | V | none: 20 | `LZ4_decompress_fast`, `LZ4_decompress_fast_usingDict`, `ZSTD_safecopy` |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 61 | V | none: 28 | `__x64_sys_ni_syscall`, `acpi_duplicate_processor_id`, `acr_is_visible` |
| other: Caller passes invalid args into func## ('<symbol>') | 50 | V | global write, read only: 20 | `__control_devkmsg`, `__show_smap`, `acpi_enforce_resources_setup` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 44 | V | none: 18 | `HUF_selectDecoder`, `acpi_get_cpu_uid`, `acpi_get_psd_map` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 44 | V | per CPU: 19 | `acpi_cpc_valid`, `acpi_map_cpuid`, `acpi_processor_get_bios_limit` |
| global_linkage: load succeeded without independent global-root prototype verification | 26 | V | none: 15 | `amd_branches_is_visible`, `amd_get_event_constraints_f17h`, `amd_get_event_constraints_f19h` |
| blocked_subprogram: pointer_provenance | 23 | V | none: 23 | `cmask_show.408`, `cmask_show.552`, `cmask_show.655` |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 23 | V | unknown loop bound, read only, pointer walk: 5 | `acpi_dev_uid_to_integer`, `acpi_ut_strlwr`, `acpi_ut_strupr` |
| offset_bounds: math between untrusted_ptr_ pointer and register with unbounded min value is not allowed | 20 | V | unknown loop bound, per CPU, pointer walk: 3 | `__zone_set_pageset_high_and_batch`, `__zone_watermark_ok`, `add_range` |
| other: # cannot write into rdonly_untrusted_mem | 18 | V | field write: 8 | `__kfifo_dma_in_finish_r`, `__put_unused_fd`, `amd_pstate_update_min_max_limit` |

Blocking callees ranked by compiled functions blocked (overlapping sets): `native_sched_clock` 8218 (not compiled, P); `sched_clock` 8207 (not compiled, P); `bpf_trace_run1` 8037 (not compiled, P); `bpf_trace_run2` 8036 (not compiled, P); `bpf_trace_run3` 8027 (not compiled, P).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261008T002802Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed compiler/KVM logs. Completed runs discard load objects/units; only two full raw directories remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).

# Whole-image batch

Compiled **13623/20,965**; admitted **391/20,965**; closure-complete **294/20,965**. All-eBPF boot/BusyBox untested.

Baseline limitation: isolated mutable state was private during O2, which can fold reads and remove writes. These counts describe that compiler output; the next full run preserves shared-state visibility.

Canonical LLVM 18.1.3 IR and saved BTF; stock canonical Linux `2d3e88d9f` KVM image, verifier limits unchanged. Every source body receives independent code generation; admission requires the stock success message for its named global root. Loads include actual compiled callees; uncompiled/unavailable callees and open bindings are link failures, not verifier rejections. The stock interface requires callee bodies, so prototype-only independent admission is unavailable. The load test entry is never executed; globals use BTF entry typing, static helpers use caller context.

| Cause × M2 idiom candidates | Functions | Owner | Three examples |
|---|---:|---|---|
| unresolved_symbol: missing BTF binding for external symbol × possible write | 1505 | SC | `LZ4_decompress_fast_usingDict`, `ZSTD_decompressBlock`, `ZSTD_estimateDStreamSize_fromFrame` |
| global_linkage: load succeeded without independent global-root prototype verification × none | 1243 | V | `ERR_getErrorString`, `FSE_isError`, `FSE_versionNumber` |
| unresolved_symbol: missing BTF binding for external symbol × indirect call, unknown loop bound, pointer walk | 271 | SC | `__traceiter_alarmtimer_cancel`, `__traceiter_alarmtimer_fired`, `__traceiter_alarmtimer_start` |
| codegen: unsupported inline assembly × field write, possible write, unknown effects, per CPU, rcu, RCU pointer load | 259 | P | `__do_trace_alarmtimer_cancel`, `__do_trace_alarmtimer_fired`, `__do_trace_alarmtimer_start` |
| unresolved_symbol: missing BTF binding for external symbol × field write, possible write | 249 | SC | `ZSTD_decompressBegin_usingDict`, `ZSTD_decompressContinueStream`, `__acpi_bus_register_driver` |
| unresolved_symbol: missing BTF binding for external symbol × possible write, unknown effects | 217 | SC | `ZSTD_DCtx_loadDictionary`, `ZSTD_DCtx_loadDictionary_byReference`, `ZSTD_freeDStream` |
| unresolved_symbol: missing BTF binding for external symbol × possible write, rcu, unknown effects | 201 | SC | `__bpf_trace_alarm_class`, `__bpf_trace_amd_pstate_cppc_req2`, `__bpf_trace_bdi_dirty_ratelimit` |
| unresolved_symbol: missing BTF binding for external symbol × lock acquire, lock release, possible write | 200 | SC | `__alps_command_mode_write_reg`, `__get_unused_fd_flags`, `__initstub__kmod_build_utility__844_641_sched_init_debug7` |
| unresolved_indirect_call × indirect call | 170 | SC | `ZSTD_freeDDict`, `__acpi_processor_get_throttling`, `__hid_hw_output_report` |
| global_linkage: load succeeded without independent global-root prototype verification × field write | 168 | V | `LZ4_setStreamDecode`, `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize` |
| unresolved_symbol: missing BTF binding for external symbol × global write, possible write | 146 | SC | `MP_processor_info`, `__UNIQUE_ID_e6xx_force_enable_hpet_401`, `__acpi_osi_setup_darwin` |
| pointer_provenance: # invalid mem access 'mem_or_null' × none | 134 | V | `acr_mask_show`, `alps_get_pkt_id_ss4_v2`, `amd_pstate_profile_get` |
| codegen: unsupported assembly register constraint {@cce} × field write, global write, lock acquire, IRQ state, lock release, possible write, unknown effects, per CPU | 130 | P | `trace_event_raw_event_alarm_class`, `trace_event_raw_event_amd_pstate_cppc_req2`, `trace_event_raw_event_console` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# × none | 125 | V | `__bpf_prog_ret0_warn`, `__bpf_prog_ret1`, `__thermal_thresholds_cmp` |
| pointer_provenance: # invalid mem access 'scalar' × none | 117 | V | `ZSTD_sizeof_DCtx`, `ZSTD_sizeof_DStream`, `__bpf_dynptr_size` |
| codegen: unsupported inline assembly × per CPU | 114 | P | `__perf_event_read_cpu`, `__srcu_read_lock`, `__srcu_read_unlock` |
| unresolved_symbol: missing BTF binding for external symbol × free, free, possible write | 110 | SC | `__bpf_prog_array_free_sleepable_cb`, `__bpf_struct_ops_map_free`, `__free_fdtable` |
| unresolved_symbol: missing BTF binding for external symbol × none | 107 | SC | `__setscheduler_class`, `acpi_fwnode_device_is_available`, `acpi_is_pnp_device` |
| unresolved_symbol: libbpf: prog '<symbol>': bad call relo against '<symbol>' in section '<symbol>' × none | 97 | SC | `__alt_reloc_selftest`, `__initstub__kmod_amd__391_1439_print_dmi_agesa7`, `__initstub__kmod_early_ioremap__438_105_check_early_ioremap_leak7` |
| unresolved_symbol: missing BTF binding for external symbol × lock acquire, IRQ state, lock release, possible write | 89 | SC | `__acct_reclaim_writeback`, `__initstub__kmod_setup__489_1308_register_kernel_offset_dumper6`, `__initstub__kmod_tree__719_4615_rcu_spawn_gp_kthreadearly` |

U effects; V types; P assembly; SC call bindings. Candidates are M2 observations, not diagnosed proofs. Closure-complete is the conjunction of current batch admissions over the recorded call graph; unavailable bodies and open indirect edges block it. Auxiliary assembly/dispatch bodies are measured separately and included in the conjunction. Raw: `results/wk-20261007T223250Z/per-function.jsonl.gz`, compressed compiler logs, objects and KVM verifier logs.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores; reruns after compiler changes).

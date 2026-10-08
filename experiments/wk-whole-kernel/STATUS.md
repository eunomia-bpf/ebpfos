# Whole-image batch

Compiled **13623/20,965**; admitted **391/20,965**; closure-complete **294/20,965**. All-eBPF boot/BusyBox untested.

Baseline limitation: isolated mutable state was private during O2, which can fold reads and remove writes. These counts describe that compiler output; the next full run preserves shared-state visibility.

Canonical LLVM 18.1.3 IR and saved BTF; stock canonical Linux `2d3e88d9f` KVM image, verifier limits unchanged. Every source body receives independent code generation; admission requires the stock success message for its named global root. Loads include actual compiled callees; uncompiled/unavailable callees and open bindings are link failures, not verifier rejections. The stock interface requires callee bodies, so prototype-only independent admission is unavailable. The load test entry is never executed; globals use BTF entry typing, static helpers use caller context.

| Cause × M2 idiom candidates | Functions | Owner | Three examples |
|---|---:|---|---|
| global_linkage: load succeeded without independent global-root prototype verification × none | 1243 | V | `ERR_getErrorString`, `FSE_isError`, `FSE_versionNumber` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>' [#] section: -# × native_effect:may_write | 990 | SC | `LZ4_decompress_fast_usingDict`, `ZSTD_estimateDStreamSize_fromFrame`, `ZSTD_getDecompressedSize` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>': -# × native_effect:may_write | 449 | SC | `ZSTD_findFrameCompressedSize`, `__UNIQUE_ID_ati_force_enable_hpet_377`, `__UNIQUE_ID_ich_force_enable_hpet_337` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# × none | 350 | SC | `ZSTD_sizeof_DCtx`, `ZSTD_sizeof_DStream`, `__bpf_dynptr_size` |
| btf_prototype: libbpf: failed to find BTF for extern '<symbol>': -# × indirect_call, loop_no_static_bound, pointer_traversal_candidate | 270 | SC | `__traceiter_alarmtimer_cancel`, `__traceiter_alarmtimer_fired`, `__traceiter_alarmtimer_start` |
| codegen: unsupported inline assembly × kernel_field_write, native_effect:may_write, native_effect:unknown, per_cpu, rcu, rcu_pointer_load_candidate | 259 | P | `__do_trace_alarmtimer_cancel`, `__do_trace_alarmtimer_fired`, `__do_trace_alarmtimer_start` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>' [#] section: -# × native_effect:may_write, native_effect:rcu, native_effect:unknown | 201 | SC | `__bpf_trace_alarm_class`, `__bpf_trace_amd_pstate_cppc_req2`, `__bpf_trace_bdi_dirty_ratelimit` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>' [#] section: -# × kernel_field_write, native_effect:may_write | 192 | SC | `ZSTD_decompressBegin_usingDict`, `ZSTD_decompressContinueStream`, `__acpi_bus_register_driver` |
| instruction: unknown opcode 8d × indirect_call | 170 | P | `ZSTD_freeDDict`, `__acpi_processor_get_throttling`, `__hid_hw_output_report` |
| global_linkage: load succeeded without independent global-root prototype verification × kernel_field_write | 168 | V | `LZ4_setStreamDecode`, `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>' [#] section: -# × native_effect:may_write, native_effect:unknown | 164 | SC | `ZSTD_DCtx_loadDictionary`, `ZSTD_DCtx_loadDictionary_byReference`, `ZSTD_freeDStream` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>' [#] section: -# × native_effect:lock_acquire, native_effect:lock_release, native_effect:may_write | 162 | SC | `__alps_command_mode_write_reg`, `__get_unused_fd_flags`, `__initstub__kmod_irqdesc__312_402_irq_sysfs_init2` |
| pointer_provenance: # invalid mem access '<symbol>' × none | 136 | SC | `acr_mask_show`, `alps_get_pkt_id_ss4_v2`, `amd_pstate_profile_get` |
| codegen: unsupported assembly register constraint {@cce} × kernel_field_write, kernel_global_write, native_effect:lock_acquire, native_effect:lock_interrupt_state, native_effect:lock_release, native_effect:may_write, native_effect:unknown, per_cpu | 130 | P | `trace_event_raw_event_alarm_class`, `trace_event_raw_event_amd_pstate_cppc_req2`, `trace_event_raw_event_console` |
| codegen: unsupported inline assembly × per_cpu | 114 | P | `__perf_event_read_cpu`, `__srcu_read_lock`, `__srcu_read_unlock` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>' [#] section: -# × free, native_effect:free, native_effect:may_write | 106 | SC | `__bpf_prog_array_free_sleepable_cb`, `__bpf_struct_ops_map_free`, `__free_fdtable` |
| unresolved_symbol: libbpf: failed to find BTF for extern '<symbol>': -# × none | 87 | SC | `__setscheduler_class`, `acpi_fwnode_device_is_available`, `acpi_is_pnp_device` |
| unresolved_symbol: libbpf: prog '<symbol>': bad call relo against '<symbol>' in section '<symbol>' × kernel_global_write | 86 | SC | `__initstub__kmod_kdebugfs__326_195_arch_kdebugfs_init3`, `__initstub__kmod_mmap__514_1598_init_user_reserve4`, `__initstub__kmod_mmap__519_1619_init_admin_reserve4` |
| unresolved_symbol: libbpf: prog '<symbol>': bad call relo against '<symbol>' in section '<symbol>' × none | 85 | SC | `__alt_reloc_selftest`, `__initstub__kmod_amd__391_1439_print_dmi_agesa7`, `__initstub__kmod_early_ioremap__438_105_check_early_ioremap_leak7` |
| global_linkage: load succeeded without independent global-root prototype verification × kernel_global_write | 82 | V | `__UNIQUE_ID_force_disable_hpet_msi_403`, `__printk_cpu_sync_put`, `acpi_ex_do_math_op` |

U effects; V types; P assembly; SC call bindings. Candidates are M2 observations, not diagnosed proofs. Closure-complete is the conjunction of current batch admissions over the recorded call graph; unavailable bodies and open indirect edges block it. Auxiliary assembly/dispatch bodies are measured separately and included in the conjunction. Raw: `results/wk-20261007T223250Z/per-function.jsonl.gz`, compressed compiler logs, objects and KVM verifier logs.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores; reruns after compiler changes).

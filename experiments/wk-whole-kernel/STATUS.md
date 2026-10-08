# Whole-image batch

Compiled **13778/20,965**; admitted **989/20,965**; closure-complete **989/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run: compiled +155, admitted +598, closure_complete +695.

The delta also includes the batch repair preserving shared-state visibility; it cannot be attributed to one owner rule.

Canonical LLVM 18.1.3 IR and saved BTF; stock canonical Linux `2d3e88d9f` KVM image, verifier limits unchanged. Every source body receives independent code generation; admission requires the stock success message for its named global root. Loads include actual compiled callees; uncompiled/unavailable callees and open bindings are link failures, not verifier rejections. The stock interface requires callee bodies, so prototype-only independent admission is unavailable. The load test entry is never executed; globals use BTF entry typing, static helpers use caller context.

| Cause × M2 idiom candidates | Functions | Owner | Three examples |
|---|---:|---|---|
| unresolved_symbol: missing BTF binding for external symbol × possible write | 1510 | SC | `FSE_readNCount`, `IO_APIC_get_PCI_irq_vector`, `ZSTD_decompressBlock` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# × none | 475 | V | `ZSTD_decompress`, `ZSTD_getDictID_fromDict`, `ZSTD_isFrame` |
| unresolved_symbol: missing BTF binding for external symbol × indirect call, unknown loop bound, pointer walk | 303 | SC | `__traceiter_alarmtimer_cancel`, `__traceiter_alarmtimer_fired`, `__traceiter_alarmtimer_start` |
| codegen: unsupported inline assembly × field write, possible write, unknown effects, per CPU, rcu, RCU pointer load | 281 | P | `__do_trace_alarmtimer_cancel`, `__do_trace_alarmtimer_fired`, `__do_trace_alarmtimer_start` |
| unresolved_symbol: missing BTF binding for external symbol × field write, possible write | 258 | SC | `ZSTD_decodeLiteralsBlock_wrapper`, `ZSTD_decompressBegin_usingDict`, `ZSTD_decompressBlock_deprecated` |
| pointer_provenance: # invalid mem access 'mem_or_null' × none | 254 | V | `__bitmap_and`, `__bitmap_andnot`, `__bitmap_complement` |
| unresolved_symbol: missing BTF binding for external symbol × possible write, rcu, unknown effects | 228 | SC | `__bpf_trace_alarm_class`, `__bpf_trace_alloc_vmap_area`, `__bpf_trace_amd_pstate_cppc_req2` |
| unresolved_symbol: missing BTF binding for external symbol × possible write, unknown effects | 223 | SC | `ZSTD_DCtx_loadDictionary`, `ZSTD_DCtx_loadDictionary_byReference`, `ZSTD_freeDStream` |
| unresolved_symbol: missing BTF binding for external symbol × lock acquire, lock release, possible write | 211 | SC | `__alps_command_mode_write_reg`, `__get_unused_fd_flags`, `__initstub__kmod_boot__402_968_hpet_insert_resource7` |
| unresolved_indirect_call × indirect call | 191 | SC | `ZSTD_freeDDict`, `__acpi_processor_get_throttling`, `__hid_hw_output_report` |
| verifier_limit: processed # insns (limit #) max_states_per_insn # total_states # peak_states # mark_read # × field write | 166 | U | `ZSTD_DCtx_setFormat`, `ZSTD_DCtx_setMaxWindowSize`, `ZSTD_DCtx_setParameter` |
| unresolved_symbol: missing BTF binding for external symbol × global write, possible write | 165 | SC | `MP_processor_info`, `__UNIQUE_ID_e6xx_force_enable_hpet_401`, `__acpi_osi_setup_darwin` |
| codegen: unsupported assembly register constraint {@cce} × field write, global write, lock acquire, IRQ state, lock release, possible write, unknown effects, per CPU | 141 | P | `trace_event_raw_event_alarm_class`, `trace_event_raw_event_amd_pstate_cppc_req2`, `trace_event_raw_event_bdi_dirty_ratelimit` |
| codegen: unsupported inline assembly × per CPU | 115 | P | `__perf_event_read_cpu`, `__srcu_read_lock`, `__srcu_read_unlock` |
| unresolved_symbol: missing BTF binding for external symbol × none | 113 | SC | `__setscheduler_class`, `acpi_fwnode_device_is_available`, `acpi_is_pnp_device` |
| unresolved_symbol: missing BTF binding for external symbol × free, free, possible write | 110 | SC | `__bpf_prog_array_free_sleepable_cb`, `__bpf_struct_ops_map_free`, `__free_fdtable` |
| unresolved_symbol: missing BTF binding for external symbol × possible write, rcu | 99 | SC | `___p4d_free_tlb`, `___pmd_free_tlb`, `___pte_free_tlb` |
| unresolved_symbol: missing BTF binding for external symbol × lock acquire, IRQ state, lock release, possible write | 96 | SC | `__acct_reclaim_writeback`, `__initstub__kmod_setup__489_1308_register_kernel_offset_dumper6`, `__initstub__kmod_tree__719_4615_rcu_spawn_gp_kthreadearly` |
| pointer_provenance: # invalid mem access 'mem_or_null' × field write | 93 | V | `FSE_initDState`, `HUF_fillDTableX2ForWeight`, `LZ4_setStreamDecode` |
| unresolved_symbol: libbpf: prog '<symbol>': bad call relo against '<symbol>' in section '<symbol>' × none | 86 | SC | `__alt_reloc_selftest`, `__initstub__kmod_amd__391_1439_print_dmi_agesa7`, `__initstub__kmod_irq_work__310_334_irq_work_init_threadsearly` |

U effects; V types; P assembly; SC call bindings. Candidates are M2 observations, not diagnosed proofs. Closure-complete is the conjunction of current batch admissions over the recorded call graph; unavailable bodies and open indirect edges block it. Auxiliary assembly/dispatch bodies are measured separately and included in the conjunction. Raw: `results/wk-20261008T002802Z/per-function.jsonl.gz`, compressed compiler logs, objects and KVM verifier logs.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores; reruns after compiler changes).

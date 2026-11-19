# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T031500Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31750 |
| compiled | 31750 |
| running_ebpf_runtime | unknown |
| verified | 20178 |
| live_replaceable | 29163 |
| native | unknown |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 20178 | 20178 | 20178 |
| trusted | 8985 | 8985 | 8985 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 2865 | 147 | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | page_fault_oops; perf_trace_task_prctl_unknown; perf_trace_cpuhp_exit |
| memory_bounds | 1221 | 497 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; set_memory_uc; set_memory_p |
| offset_bounds | 1003 | 348 | value -17179869184 makes rdonly_mem pointer be out of bounds | add_sysfs_param; dec_ucount; __resched_curr |
| other | 820 | 103 | program of this type cannot use helper bpf_unspec#0 | kernel_ident_mapping_free; flush_tlb_multi; __x64_sys_getrlimit |
| program_context | 312 | 45 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 198 | 116 | recursive call from __nla_validate_parse() to __nla_validate_parse() | native_scalar_record_arg; check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id |
| stack | 87 | 34 | invalid size of register spill | __arg_track_join; proc_task_name; intel_pmu_drain_pebs_icl |
| ownership | 80 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 65 | 20 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| pointer_member_access | 56 | 21 | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | srcu_barrier; trace_event_dyn_try_get_ref; alloc_fs_context |
| memory_alignment | 24 | 5 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | __x64_sys_dup2; uart_ioctl; folio_lock_anon_vma_read |
| loop_bound | 11 | 11 | infinite loop detected at insn 55 | tracing_wait_pipe; acpi_power_get_inferred_state; dequeue_signal |
| register_initialization | 6 | 3 | R2 !read_ok | do_sigaction; hash_cands; verify_reserved_gdb |
| scalar_argument | 4 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |

Recorded entries by tier: trusted 7285 unknown 2404 verified 22061.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1967 |
| aot_outside_core_text | 21 |
| runtime_hang | 6 |
| export_failed | 1 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 29163 | HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector; I_BDEV |
| loading | missing_recorded_diagnostic | 8985 | IO_APIC_get_PCI_irq_vector; ____sys_recvmsg; ____sys_sendmsg |
| replacement | missing_same_image_transaction_receipt | 1974 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| loading | no_prepared_source_body | 1973 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage | 613 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The runtime transaction workloads match native Linux.

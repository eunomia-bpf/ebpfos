# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261121T213315Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `c6426300d83284b1a41d6fc039ca20944912e017`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 6484992 B, 2026-11-21T21:32:58+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 168526568 B, 2026-11-21T21:32:47+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4842496 B, 2026-11-21T19:50:48+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 147080808 B, 2026-11-21T19:50:42+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 30738 |
| compiled | 30738 |
| running_ebpf_from_boot | 30737 |
| verified | 20539 |
| live_replaceable | unknown |
| native | 1 |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | native | network | True | 1 |  |  |  |
| boot | native | filesystems | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| boot | aot | network | True | 1 |  |  |  |
| boot | aot | filesystems | True | 1 |  |  |  |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 3278 | 179 | math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed | page_fault_oops; perf_trace_task_prctl_unknown; perf_trace_cpuhp_exit |
| offset_bounds | 1375 | 514 | value -17179869184 makes rdonly_mem pointer be out of bounds | phys_pud_init; bpf_tail_call_direct_fixup; add_sysfs_param |
| memory_bounds | 1331 | 547 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; process_scheduled_works; set_memory_uc |
| other | 910 | 118 | program of this type cannot use helper bpf_unspec#0 | phys_p4d_init; kernel_ident_mapping_free; flush_tlb_multi |
| program_context | 324 | 44 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 202 | 109 | recursive call from __nla_validate_parse() to __nla_validate_parse() | check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id; btf_native_pointer_word |
| stack | 92 | 33 | invalid size of register spill | __arg_track_join; proc_task_name; intel_pmu_drain_pebs_icl |
| ownership | 74 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 66 | 20 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| memory_alignment | 25 | 6 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | uart_ioctl; folio_lock_anon_vma_read; __x64_sys_getdents |
| pointer_member_access | 21 | 8 | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | trace_event_dyn_try_get_ref; trace_event_dyn_put_ref; d_add |
| loop_bound | 14 | 14 | infinite loop detected at insn 55 | tracing_wait_pipe; update_tracer_options; acpi_power_get_inferred_state |
| register_initialization | 4 | 3 | R4 !read_ok | hash_cands; verify_reserved_gdb; ext4_xattr_value_same |
| scalar_argument | 3 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |

Recorded entries by tier: trusted 7722 unknown 2477 verified 20539.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 10198 | IO_APIC_get_PCI_irq_vector; ____ip_mc_inc_group; ____sys_recvmsg |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The workload comparison observations are retained; output equality is not a measurement precondition.

Census1899 completed at22:56:13 UTC on kernelc6426300d8: all19 batches
collected30738 entry rows, with20539 normal-verifier acceptances. Host reader
1900 published column4 from that retained census and the export fallback,
without rerunning boot or live. Incomplete, budget-exceeded and infrastructure
outcomes remain separate from rejections and admissions. The census records
Native4842496B/mtime_ns1795297597484510119; its incremental preparation
updated the Native image after the earlier boot comparison. The AOT image
remains6484992B/mtime_ns1795296778476572299. The original boot observations
remain in the saved raw folder; this later Native timestamp is not substituted
for their input record. Manual object load1898 is retained in manual-load.csv
and is a trusted load/publication observation, not a normal-verifier result.

# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `unrecorded`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

| Measure | Definitions |
|---|---:|
| definitions | 22217 |
| compiled | 22217 |
| running_ebpf_from_boot | 22216 |
| verified | 15540 |
| live_replaceable | unknown |
| native | 1 |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Live transaction: aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the per-view kernel rule publishes through a cgroup (image-link --cgroup), so this image has no aot live arm; number 5 keeps the runtime path's answer, and the aot path's number stays unknown for this configuration, not zero.

Live transaction: number 5 comes from the runtime path: the aot live arm did not run on this image.

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 1814 | 123 | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | page_fault_oops; perf_trace_task_prctl_unknown; perf_trace_cpuhp_exit |
| memory_bounds | 859 | 295 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; set_memory_uc; set_memory_p |
| offset_bounds | 795 | 272 | value -17179869184 makes rdonly_mem pointer be out of bounds | phys_pud_init; add_sysfs_param; dec_ucount |
| other | 740 | 95 | program of this type cannot use helper bpf_unspec#0 | phys_p4d_init; kernel_ident_mapping_free; flush_tlb_multi |
| program_context | 213 | 33 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 105 | 75 | recursive call from __btf_int_word_field() to __btf_int_word_field() | native_scalar_record_arg; check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id |
| ownership | 79 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 55 | 17 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| stack | 52 | 23 | cannot spill pointers to stack into stack frame of the caller | __arg_track_join; proc_task_name; intel_pmu_drain_pebs_icl |
| pointer_member_access | 31 | 10 | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | srcu_barrier; trace_event_dyn_try_get_ref; alloc_fs_context |
| memory_alignment | 15 | 5 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 8 | __x64_sys_dup2; folio_lock_anon_vma_read; __x64_sys_getdents |
| loop_bound | 10 | 10 | infinite loop detected at insn 55 | tracing_wait_pipe; show_pwq; setup_boot_kprobe_events |
| scalar_argument | 4 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |
| register_initialization | 1 | 1 | R2 !read_ok | hash_cands |

Recorded entries by tier: trusted 4776 unknown 1901 verified 15540.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | [Errno 2] No such file or directory: '/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z/live/live/runtime/run/transaction.json.gz' | 22076 | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 6676 | IO_APIC_get_PCI_irq_vector; __UNIQUE_ID_pci_fixup_amd_ehci_pme_532; __UNIQUE_ID_pci_invalid_bar_516 |
| replacement | missing_same_image_transaction_receipt | 141 | __do_trace_contention_begin.11575; __do_trace_contention_begin.5637; __do_trace_contention_begin.5650 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The workload comparison observations are retained; output equality is not a measurement precondition.

2026-11-22 retained census: job 1931/trial1795321394861693790 succeeded on kernel7538567c23, 15,540 accepted of22,217 entries. Post-checkout make-n and completed worker each show CC0/LD0/AR0. Publication1943/trial1795334917741481747 read retained inputs only (worker CC0/LD0/AR0), but returned1 because its legacy retained_raw already ended in /live while the current reader appends /live. The actual raw/live/runtime/run/transaction.json.gz exists. This intermediate publication leaves column5 unknown; the next read will explicitly pass --live-raw naming the measurement root, with no guest replay. Earlier column5 was20,117 and is not an observed regression. Census failures/incomplete outcomes remain recorded.

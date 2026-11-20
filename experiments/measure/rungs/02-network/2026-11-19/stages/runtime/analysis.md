# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T201928Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `7538567c23e20a0480e3e0b4777359f5983dd5f4`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 5436416 B, 2026-11-19T20:19:14+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 141422224 B, 2026-11-19T20:19:05+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4146176 B, 2026-11-19T07:08:03+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 124870864 B, 2026-11-19T07:07:57+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 26867 |
| compiled | 26867 |
| running_ebpf_runtime | unknown |
| verified | 19457 |
| live_replaceable | 24327 |
| native | unknown |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | native | network | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| boot | aot | network | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Live transaction: aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the per-view kernel rule publishes through a cgroup (image-link --cgroup), so this image carries no aot live arm; number 5 keeps the runtime path's answer and the aot path's number stays unknown for this configuration, not zero.

Live transaction: number 5 comes from the runtime path: the aot live arm did not run on this image.

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 19457 | 19457 | 19457 |
| trusted | 4870 | 4870 | 4870 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 1739 | 127 | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | show_state_filter; choose_idle_cpu; do_jit |
| memory_bounds | 748 | 321 | invalid access to memory, mem_size=1 off=1 size=1 | msi_mode_show; call_rcu_tasks; check_all_holdout_tasks |
| offset_bounds | 637 | 269 | value -17179869184 makes rdonly_mem pointer be out of bounds | add_sysfs_param; pull_rt_task; info_print_prefix |
| other | 539 | 86 | program of this type cannot use helper bpf_unspec#0 | process_scheduled_works; initialize_tlbstate_and_flush; copy_from_kernel_nofault_allowed |
| program_context | 216 | 30 | program must be sleepable to call sleepable kfunc _copy_from_user | btf_get_info_by_fd; post_copy_siginfo_from_user; __x64_sys_rt_sigsuspend |
| call_structure | 125 | 67 | recursive call from __nla_validate_parse() to __nla_validate_parse() | native_scalar_record_arg; check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id |
| ownership | 61 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; load_current_idt |
| stack | 49 | 30 | cannot spill pointers to stack into stack frame of the caller | __arg_track_join; record_print_text; fill_from_stack |
| btf_prototype | 43 | 13 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| pointer_member_access | 29 | 12 | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | srcu_barrier; alloc_fs_context; trace_event_dyn_put_ref |
| memory_alignment | 15 | 5 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | __x64_sys_dup2; folio_lock_anon_vma_read; __x64_sys_getdents |
| loop_bound | 6 | 6 | infinite loop detected at insn 55 | tracing_wait_pipe; seq_buf_do_printk; acpi_power_on_list |
| scalar_argument | 3 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; pt_config_buffer |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |
| register_initialization | 1 | 1 | R2 !read_ok | hash_cands |

Recorded entries by tier: trusted 6097 unknown 1976 verified 18794.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1830 |
| aot_outside_core_text | 15 |
| runtime_hang | 6 |
| export_failed | 1 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 24327 | IO_APIC_get_PCI_irq_vector; I_BDEV; SEQ_printf |
| loading | missing_recorded_diagnostic | 4870 | ____sys_recvmsg; ___bpf_copy_key; ___d_drop |
| replacement | missing_same_image_transaction_receipt | 1951 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| loading | no_prepared_source_body | 1950 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-22, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261119T201928Z/live/runtime | 589 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: failed. replacement transaction reported failures: returncode=-22, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261119T201928Z/live/runtime

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This stage failed; earlier completed snapshots remain available.

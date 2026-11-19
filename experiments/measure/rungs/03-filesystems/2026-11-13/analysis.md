# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261113T062008Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

The attempt's raw `/workspaces/store/trees/edit-loop-native/raw/measure-20261113T062008Z` is now an empty directory: 0 entries, so the images it read can no longer be placed by file time at all.

| Measure | Definitions |
|---|---:|
| definitions | 29904 |
| compiled | 29904 |
| running_ebpf_from_boot | 29900 |
| verified | 11093 |
| live_replaceable | unknown |
| native | 4 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 8543 | 81 | program of this type cannot use helper bpf_unspec#0 | blk_mq_dispatch_queue_requests; blk_mq_stop_hw_queues; blk_mq_exit_hctx |
| pointer_provenance | 5878 | 173 | R1 invalid mem access 'scalar' | bio_split_to_limits; bio_will_gap; set_blocksize |
| verifier_limit | 1063 | 2 | BPF program is too large. Processed 32000001 insn | __traceiter_block_bio_remap; __traceiter_block_rq_issue; __traceiter_cap_capable |
| memory_bounds | 925 | 480 | invalid access to memory, mem_size=1 off=1 size=1 | bio_cpu_dead; bdev_free_inode; map_files_d_revalidate |
| memory_write_authority | 610 | 18 | R1 cannot write into rdonly_untrusted_mem | blk_mq_free_tag_set; vmscape_update_mitigation; rfds_select_mitigation |
| loop_bound | 522 | 96 | infinite loop detected at insn 10 | blk_mq_alloc_set_map_and_rqs; find_filesystem; get_bdev_super |
| offset_bounds | 449 | 212 | value -2147483648 makes mem pointer be out of bounds | d_absolute_path; sget_fc; btf_prepare_func_args |
| program_context | 243 | 40 | program must be sleepable to call sleepable kfunc _copy_from_user | comm_write; __x64_sys_llistxattr; path_setxattrat |
| call_structure | 212 | 111 | recursive call from __nla_validate_parse() to __nla_validate_parse() | bpf_native_classes; do_check_common; operations_alloc |
| register_initialization | 144 | 6 | R3 !read_ok | sparse_index_alloc; btf_verifier_log_vsi; trace_output_call |
| no_diagnostic | 83 | 1 | no terminating verifier diagnostic | native_call_named_args; bpf_check_btf_info; kill_pid_usb_asyncio |
| stack | 49 | 25 | invalid size of register spill | bio_copy_data; mapping_try_invalidate; print_worker_info |
| btf_prototype | 44 | 19 | arg#0 expected pointer to stack or const struct bpf_dynptr | bpf_list_push_front_impl; adjust_scalar_min_max_vals; try_enable_preferred_console |
| ownership | 37 | 2 | R1 must be referenced or trusted | kmsg_dump_get_buffer; exit_cred_namespaces; poll_select_set_timeout |
| pointer_member_access | 2 | 1 | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | d_add; __d_add |
| return_abi | 2 | 2 | Global function next_tgid() return value not void or scalar. Only those are supported. | next_tgid; format_decode |
| btf_metadata | 1 | 1 | struct ext4_renament doesn't have field at offset 25 | ext4_resetent |

Recorded entries by tier: pipeline_bug 3 trusted 18808 verified 11093.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-12 | 2 | check_kfunc_call; x64_sys_call |
| loading | export_errno_14 | 1 | futex_unlock_pi |
| loading | pipeline_bug_-524 | 1 | futex_wake_op |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 18807 | BUG_func; IO_APIC_get_PCI_irq_vector; SEQ_printf |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

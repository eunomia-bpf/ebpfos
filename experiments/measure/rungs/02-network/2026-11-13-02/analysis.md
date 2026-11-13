# Kernel measurement

Path: build. Stage: boot.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261113T191450Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 25987 |
| compiled | 25987 |
| running_ebpf_from_boot | unknown |
| verified | 11800 |
| live_replaceable | unknown |
| native | unknown |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 7661 | 185 | R1 invalid mem access 'scalar' | blk_mq_dispatch_queue_requests; bio_split_to_limits; bio_will_gap |
| verifier_limit | 1071 | 2 | BPF program is too large. Processed 32000001 insn | __traceiter_block_bio_remap; __traceiter_block_rq_issue; __traceiter_cap_capable |
| memory_bounds | 1038 | 494 | invalid access to memory, mem_size=1 off=1 size=1 | bio_cpu_dead; bdev_free_inode; map_files_d_revalidate |
| offset_bounds | 981 | 264 | R4 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | __do_trace_iomap_invalidate_folio; __do_trace_iomap_iter_dstmap; d_absolute_path |
| loop_bound | 849 | 137 | infinite loop detected at insn 9 | blk_mq_alloc_set_map_and_rqs; __blkdev_issue_write_zeroes; simple_xattr_obj_cmpfn |
| memory_write_authority | 760 | 19 | R1 cannot write into rdonly_untrusted_mem | blk_mq_free_tag_set; vmscape_update_mitigation; rfds_select_mitigation |
| other | 707 | 109 | program of this type cannot use helper bpf_unspec#0 | blk_mq_stop_hw_queues; blk_mq_exit_hctx; blk_queue_enter |
| no_diagnostic | 319 | 1 | no terminating verifier diagnostic | native_call_named_args; bpf_check_btf_info; kill_pid_usb_asyncio |
| program_context | 272 | 37 | program must be sleepable to call sleepable kfunc _copy_from_user | comm_write; __x64_sys_llistxattr; path_setxattrat |
| call_structure | 196 | 96 | recursive call from __nla_validate_parse() to __nla_validate_parse() | bpf_native_classes; do_check_common; operations_alloc |
| register_initialization | 171 | 8 | R3 !read_ok | sparse_index_alloc; out_of_memory; extend_brk |
| stack | 52 | 27 | invalid size of register spill | bio_copy_data; mapping_try_invalidate; print_worker_info |
| ownership | 44 | 2 | R1 must be referenced or trusted | copy_creds; kmsg_dump_get_buffer; exit_cred_namespaces |
| btf_prototype | 39 | 20 | arg#0 expected pointer to stack or const struct bpf_dynptr | bpf_list_push_front_impl; adjust_scalar_min_max_vals; try_enable_preferred_console |
| memory_alignment | 21 | 10 | misaligned access off (0x0; 0xffffffffffffffff)+4 size 4 | kernfs_vma_access; perf_ioctl; folio_get_anon_vma |
| pointer_member_access | 4 | 2 | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | d_add; trace_event_dyn_try_get_ref; trace_event_dyn_put_ref |
| return_abi | 2 | 2 | Global function next_tgid() return value not void or scalar. Only those are supported. | next_tgid; format_decode |

Recorded entries by tier: trusted 13947 verified 12040.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| — | None recorded at this stage | — | — |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 14187 | BUG_func; IO_APIC_get_PCI_irq_vector; SEQ_printf |

Result: failed. boot exited 1; see /workspaces/store/trees/edit-loop-native/raw/measure-20261113T191450Z/boot.log

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This stage failed; earlier completed snapshots remain available.

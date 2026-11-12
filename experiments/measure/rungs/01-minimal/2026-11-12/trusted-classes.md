# Refused definitions by final verifier diagnostic

Trusted definitions: 13766. Each definition is counted once. Raw multiline load diagnostics take precedence over retained export summaries.

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 5668 | 58 | program of this type cannot use helper bpf_unspec#0 | blk_mq_stop_hw_queues; __blkdev_issue_write_zeroes; blk_rq_unmap_user |
| pointer_provenance | 4763 | 143 | R1 invalid mem access 'scalar' | blk_mq_dispatch_queue_requests; blk_mq_exit_hctx; bio_split_to_limits |
| memory_bounds | 1496 | 597 | access beyond struct tracepoint_func at off 24 size 8 | __traceiter_block_bio_remap; __traceiter_block_rq_issue; bio_cpu_dead |
| loop_bound | 357 | 82 | infinite loop detected at insn 9 | blk_mq_alloc_set_map_and_rqs; find_filesystem; get_bdev_super |
| memory_write_authority | 354 | 19 | R1 cannot write into rdonly_untrusted_mem | blk_mq_free_tag_set; vmscape_update_mitigation; rfds_select_mitigation |
| offset_bounds | 336 | 149 | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | d_absolute_path; sget_fc; btf_prepare_func_args |
| verifier_limit | 216 | 2 | The sequence of 65537 jumps is too complex. | utf16s_to_utf8s; llist_add.16067; set_zone_contiguous |
| program_context | 170 | 31 | program must be sleepable to call sleepable kfunc _copy_from_user | comm_write; __x64_sys_llistxattr; path_setxattrat |
| register_initialization | 110 | 7 | R3 !read_ok | sparse_index_alloc; btf_verifier_log_vsi; trace_output_call |
| call_structure | 107 | 76 | recursive call from btf_field_ranges() to btf_field_ranges() | bpf_native_classes; do_check_common; operations_alloc |
| btf_prototype | 35 | 18 | arg#0 expected pointer to stack or const struct bpf_dynptr | bpf_list_push_front_impl; adjust_scalar_min_max_vals; try_enable_preferred_console |
| no_diagnostic | 34 | 1 | no terminating verifier diagnostic | copy_from_bpfptr.10198; bpf_check_btf_info; kill_pid_usb_asyncio |
| btf_metadata | 31 | 16 | struct acpi_object_common doesn't have field at offset 13 | native_call_abi; __intel_pmu_snapshot_branch_stack; acpi_extract_apple_properties |
| ownership | 30 | 1 | R1 must be referenced or trusted | kmsg_dump_get_buffer; poll_select_set_timeout; shmem_writeout |
| stack | 27 | 17 | invalid read from stack R2 off=0 size=1 | bio_copy_data; mapping_try_invalidate; print_worker_info |
| pointer_member_access | 27 | 22 | cannot access ptr member predicate_op with moff 16 in struct acpi_control_state with off 16 size 4 | kmem_cache_return_sheaf; set_rbtree_add_callback_state; match_device |
| native_variadic_abi | 3 | 1 | The function __SCT__WARN_trap with variable args is unsupported. | bpf_prog_load; __sys_bpf; futex_lock_pi_atomic |
| return_abi | 2 | 2 | Global function next_tgid() return value not void or scalar. Only those are supported. | next_tgid; format_decode |

Recorded entries by tier: pipeline_bug 1 trusted 13767 verified 7559.

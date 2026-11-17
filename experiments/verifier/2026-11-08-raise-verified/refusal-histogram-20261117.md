# Refused definitions by final verifier diagnostic

Verified definitions: 16839. Refused definitions: 9527. Each definition is counted once. Normal-load census: `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261117T010748Z/entries.csv` (31,690 rows: verified 16,839, rejected 9,527, load_infrastructure 3,230, incomplete 1,098, budget_exceeded 996). Only completed verifier rejections enter the refusal table; incomplete and infrastructure outcomes retain unknown tier.

Rows in this table are the rejected tier only; the successful cohort of the refusal classes is the 9,527-row denominator, not 31,690.

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 3702 | 160 | R1 invalid mem access 'scalar' | x86_pmu_stop; bdev_count_inflight_rw; prev_badblocks |
| memory_bounds | 1725 | 758 | invalid access to memory, mem_size=8 off=8 size=8 | blk_mq_dispatch_rq_list; part_inflight_show; part_uevent |
| offset_bounds | 1664 | 502 | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | cpu_show_mds; __do_trace_pcie_link_event; pci_reset_function_locked |
| other | 1459 | 70 | scalar pointer offset -9223372036854775808 is not allowed | __bitmap_weighted_or; __initstub__kmod_aperfmperf__213_546_bp_init_aperfmperfearly; __find_nth_bit |
| program_context | 315 | 43 | program must be sleepable to call sleepable kfunc _copy_from_user | kstrtouint_from_user; uart_set_rs485_config; copy_clone_args_from_user |
| call_structure | 166 | 96 | recursive call from __nla_validate_parse() to __nla_validate_parse() | emit_bpf_dispatcher; native_result_buffer_state; operations_alloc |
| register_initialization | 144 | 9 | R0 !read_ok | alloc_low_pages; set_worker_desc; kthread |
| ownership | 76 | 2 | R1 must be referenced or trusted | devkmsg_llseek; copy_creds; tick_check_new_device |
| memory_alignment | 71 | 9 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | page_cache_pipe_buf_try_steal; anon_pipe_put_page; perf_ibs_stop |
| verifier_limit | 66 | 1 | The sequence of 1048577 jumps is too complex. | acpi_rs_get_pci_routing_table_length; bpf_prog_array_copy_info; __iov_iter_get_pages_alloc |
| btf_prototype | 61 | 23 | arg#0 has unsupported set of tags | ioapic_configure_entry; try_enable_preferred_console; adjust_scalar_min_max_vals |
| stack | 52 | 23 | invalid read from stack R2 off=0 size=1 | print_worker_info; mapping_try_invalidate; begin_new_exec |
| loop_bound | 9 | 9 | infinite loop detected at insn 227 | show_all_workqueues; setup_boot_kprobe_events; dequeue_signal |
| global_linkage | 6 | 1 | callback function not static | bpf_native_prog_init; event_function_call; securityfs_remove |
| pointer_member_access | 6 | 4 | cannot access ptr member module with moff 0 in struct (anon) with off 0 size 4 | trace_event_dyn_try_get_ref; d_add; trace_event_dyn_put_ref |
| scalar_argument | 3 | 1 | R2 is not a scalar | __apply_microcode_amd; perf_restore_debug_store; __apply_microcode |
| return_abi | 2 | 2 | Global function next_tgid() return value not void or scalar. Only those are supported. | next_tgid; format_decode |

The cpumask row is the one class with a landed compiler fix (`d9bd3a9f7c`, punned single-index GEP into a fixed global bounded by its declared extent); its after-count comes from the fix proof batch, not from this pre-fix census.

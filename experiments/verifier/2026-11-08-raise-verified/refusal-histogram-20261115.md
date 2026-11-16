# Refused definitions by final verifier diagnostic

Trusted definitions: 7955. Each definition is counted once. Normal-load census: `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261115T112238Z/entries.csv`. Only completed verifier rejections enter the refusal table; incomplete and infrastructure outcomes retain unknown tier.

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 2554 | 144 | R1 invalid mem access 'scalar' | virtqueue_resize_packed; virtqueue_enable_cb_prepare; virtqueue_add_inbuf_premapped |
| register_initialization | 1770 | 7 | R12 !read_ok | sysvec_reschedule_ipi; kernel_termios_to_user_termios; uart_hangup |
| offset_bounds | 1114 | 346 | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | __do_trace_local_timer_exit; platform_unregister_drivers; cpu_cache_sysfs_exit |
| memory_bounds | 1107 | 537 | invalid access to memory, mem_size=8 off=8 size=8 | virtqueue_map_page_attrs; vp_active_vq; vp_vring_interrupt |
| other | 716 | 43 | scalar pointer offset -9223372036854775808 is not allowed | tty_release_struct; send_break; tty_buffer_request_room |
| program_context | 218 | 42 | program must be sleepable to call sleepable kfunc _copy_from_user | uart_set_rs485_config; copy_clone_args_from_user; ptrace_writedata |
| memory_alignment | 172 | 25 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | filemap_get_entry; bpf_timer_cancel_async; task_file_seq_stop |
| call_structure | 106 | 70 | recursive call from __nla_validate_parse() to __nla_validate_parse() | parse_probe_arg; native_result_buffer_state; operations_alloc |
| btf_prototype | 58 | 29 | arg#0 has unsupported set of tags | ioapic_configure_entry; spectre_v2_apply_mitigation; try_enable_preferred_console |
| ownership | 57 | 2 | R1 must be referenced or trusted | devkmsg_llseek; copy_creds; tick_check_new_device |
| verifier_limit | 40 | 2 | The sequence of 1048577 jumps is too complex. | idr_destroy; unwind_init; seq_put_decimal_ll |
| stack | 30 | 16 | invalid size of register spill | mapping_try_invalidate; begin_new_exec; perf_event_ksymbol |
| global_linkage | 5 | 1 | callback function not static | bpf_native_prog_init; event_function_call; ext4_es_insert_extent |
| pointer_member_access | 5 | 4 | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | trace_event_dyn_try_get_ref; d_add; kernfs_notify |
| loop_bound | 1 | 1 | infinite loop detected at insn 92 | fprop_fraction_percpu |
| return_abi | 1 | 1 | Global function next_tgid() return value not void or scalar. Only those are supported. | next_tgid |
| scalar_argument | 1 | 1 | R2 is not a scalar | __apply_microcode |

Recorded entries by tier: trusted 7955 unknown 12909 verified 10819.

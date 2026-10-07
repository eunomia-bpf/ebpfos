# Minimal BusyBox: partition diagnostic

Pin `20261006-2d3e88d9f`; 20,965 original LLVM bodies. **Analysis grouping, not a verified component package.** No native binding or code generation.

## Grouping and scope

The C++ structure pass recovers each function’s original debug compilation unit, the callback tables and their declared members, stores/atomic stores/assembly outputs and IR instruction size. Each configured source compilation unit seeds a group. Only objects present in the matching LTO configuration participate. The C++ partitioner merges two groups when their measured mutual edge exceeds half of **both** groups’ incident calls, including internal calls. This is a locality heuristic. It does not merge merely to eliminate field-sharing counts, which are function/type obligations.

This is a source-object and measured-call partition baseline. Ops-table membership is recorded across groups, including generic/shared helpers. Exact Kbuild object-to-Kconfig expression attribution, syscall/export annotations, and source/BTF field-path recovery are not implemented here. Configured-unit presence establishes feature selection, not which Kconfig declaration owns every body. These omissions prevent calling this the final functional-unit partition.

## Observed call rate and size

| Mode | Groups | Traced mapped calls | Cross-group calls | Cross-group share | Multi-group IR write paths | Multi-group known global objects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| source objects | 972 | 107377 | 67903 | 63.24% | 2243 | 270 |
| mutual-hot-edge refinement | 972 | 107377 | 67903 | 63.24% | 2243 | 270 |

Unmapped trace calls: 7; parse failures: 0. Merges: 0. This is the share of ftrace-visible calls on the recorded BusyBox workload, not all calls: inlined bodies, notrace code and unrecorded callers are outside it. It is not an end-state performance result.

Group sizes: minimum 1, median 9, maximum 331 source functions. Size below is source functions and original LLVM instructions, not BPF instructions or JIT bytes. Full memberships, all table associations and all write intersections are in the raw JSON.

| Largest group (representative function) | Source functions | LLVM instructions | Source compilation units |
| --- | ---: | ---: | --- |
| ___migrate_enable | 331 | 9777 | kernel/sched/core.c |
| ___perf_sw_event | 302 | 19829 | kernel/events/core.c |
| __find_next_entry | 271 | 11689 | kernel/trace/trace.c |
| __add_used_btf | 239 | 29008 | kernel/bpf/verifier.c |
| __accumulate_pelt_segments | 222 | 11588 | kernel/sched/build_policy.c |
| __btf_array_show | 204 | 16252 | kernel/bpf/btf.c |
| __add_hash_entry | 196 | 9120 | kernel/trace/ftrace.c |
| __x64_sys_accept | 190 | 190 | kernel/sys_ni.c |
| __bpf_trace_workqueue_activate_work | 187 | 9300 | kernel/workqueue.c |
| __finish_swait | 187 | 7413 | kernel/sched/build_utility.c |
| ___bpf_copy_key | 181 | 9068 | kernel/bpf/syscall.c |
| __dev_printk | 177 | 5899 | drivers/base/core.c |
| __bpf_trace_balance_dirty_pages | 174 | 5924 | fs/fs-writeback.c |
| __bpf_async_init | 167 | 3865 | kernel/bpf/helpers.c |
| __check_sticky | 156 | 7389 | fs/namei.c |

## Writes shared between groups

15224 store/atomic/assembly-output sites cannot be assigned a known object/field path. IR struct types can be folded across unrelated C structures (observed in the console/pipe inventory), so the 2243 shared IR paths are **candidates**, not a BTF ownership proof. Array indices can be dynamic and offsets can overlap without identical paths. The global-object count identifies known GlobalVariable bases, not disjoint byte-range writes; different fields of one global may have different owners. No zero-conflict claim is made.

| Known global object (first 20) | Writer groups |
| --- | --- |
| ROOT_DEV | __initstub__kmod_setup__486_210_init_x86_sysctl3, do_mount_root (2 groups) |
| __cachemode2pte_tbl | __bpf_trace_tlb_flush, cattr_name (2 groups) |
| __cpu_online_mask | __bpf_trace_cpuhp_enter, __get_wchan, ap_calibrate_delay (3 groups) |
| __cpu_possible_mask | __bpf_trace_cpuhp_enter, arch_match_cpu_phys_id (2 groups) |
| __cpu_present_mask | __bpf_trace_cpuhp_enter, arch_match_cpu_phys_id (2 groups) |
| __irq_regs | __apic_intr_mode_select, __bpf_trace_vector_activate (2 groups) |
| __ns_tree_gen_id.namespace_cookie | __cleanup_mnt, __ns_tree_add_raw (2 groups) |
| __num_online_cpus | __bpf_trace_cpuhp_enter, __get_wchan, ap_calibrate_delay (3 groups) |
| __num_possible_cpus | __bpf_trace_cpuhp_enter, arch_match_cpu_phys_id (2 groups) |
| __preempt_count | BUG_func, ____fput, ___bpf_copy_key, ___d_drop, ___free_pages, ___kmalloc_large_node, ___migrate_enable, ___perf_sw_event … (222 groups) |
| __pte2cachemode_tbl | __bpf_trace_tlb_flush, cattr_name (2 groups) |
| __softirq_pending | __bpf_trace_hrtimer_class, __bpf_trace_irq_handler_entry, __bpf_trace_workqueue_activate_work, __do_trace_hrtimer_cancel (4 groups) |
| __supported_pte_mask | __bpf_trace_tlb_flush, __initstub__kmod_setup__486_210_init_x86_sysctl3 (2 groups) |
| _brk_end | __bpf_trace_tlb_flush, __initstub__kmod_setup__486_210_init_x86_sysctl3 (2 groups) |
| _totalram_pages | ___free_pages, __free_pages_memory (2 groups) |
| acpi_current_gpe_count | acpi_ev_create_gpe_block, acpi_ut_init_globals (2 groups) |
| acpi_dbg_level | acpi_ex_start_trace_method, acpi_ns_dump_entry (2 groups) |
| acpi_device_lock | __acpi_power_on, __acpi_probe_device_table, acpi_backlight, acpi_check_wakeup_handlers (4 groups) |
| acpi_disabled | __acpi_acquire_global_lock, __acpi_bus_register_driver (2 groups) |
| acpi_fixed_event_count | acpi_any_fixed_event_status_set, acpi_ut_init_globals (2 groups) |

Raw: `results/m2-switching-design-20261006.tar.gz`; matching IR/config/trace in [canonical inputs](canonical.json). Product-path partition analysis is C++; Python only parses the recorded trace, invokes tools and reports. This diagnostic supplies no admission evidence; the current closure headline is in [STATUS.md](STATUS.md).

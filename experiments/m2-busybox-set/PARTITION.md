# Minimal BusyBox: partition diagnostic

Pin `20261006-2d3e88d9f`; 20,965 original LLVM bodies. **Analysis grouping, not a verified component package.** No native binding or code generation.

## Grouping and scope

The C++ structure pass recovers each function’s original debug compilation unit, the callback tables and their declared members, stores/atomic stores/assembly outputs and IR instruction size. Each configured source compilation unit seeds a group. Only objects present in the matching LTO configuration participate. The C++ partitioner merges two groups when their measured mutual edge exceeds half of **both** groups’ incident calls, including internal calls. This is a locality heuristic. It does not merge merely to eliminate field-sharing counts, which are function/type obligations.

This is a source-object and measured-call partition baseline. Ops-table membership is recorded across groups, including generic/shared helpers. Exact Kbuild object-to-Kconfig expression attribution and syscall/export annotations remain open. The BTF field census below adds known co-write edges; the current grouping heuristic still uses calls alone. Configured-unit presence establishes feature selection, not which Kconfig declaration owns every body. These omissions prevent calling this the final functional-unit partition.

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

## Source-BTF field declarations

Read-only LLVM/libbpf census: **17,218/65,590 recognized IR write sites map to exact declared BTF field spans**, 14,006 have alloca bases, and 34,366 remain unresolved. Across the mapped sites, 3,872 member declarations are written; **818 are written by more than one source group**. The known co-write graph has 26,920 group-pair edges; 0 functions lack a group.

Identity is the declaring BTF struct ID and member index in this pinned image, not the folded LLVM struct spelling. Nested/global views of the same member join; unrelated source structs with identical LLVM layouts stay separate. Counts describe writes to field declarations across possible object instances, not concurrent writes to the same object or a permission/ownership proof. Array-of-struct elements share their declared member identity; scalar-array writes remain unresolved.

The census handles stores, atomics and constant-length memory intrinsics through unique BTF function-argument prototypes, directly named BTF globals, exact pointer-typed field loads and direct pointer-returning callees with matching source declarations, with unanimous zero-offset acyclic PHI/select merges, at constant nonnegative offsets and exact member widths. Loaded/returned/merged pointers retain only their nominal BTF target layout; this establishes neither actual object type nor bounds, lifetime or verifier trust. Whole/spanning writes, partial fields, unions, bitfields, dynamic offsets, erased/ambiguous prototypes, integer-to-pointer conversions, conflicting/cyclic/interior-pointer merges, indirect call results and void-pointer payloads remain unresolved. Assembly-output writes are outside this census. Alloca classification is not an escape/lifetime proof. This partial set cannot establish exclusive ownership, all layout users, complete migration roots or a zero-conflict partition.

| Known shared member (first 20) | Writer source groups | Source functions |
| --- | ---: | ---: |
| struct list_head.next (BTF 45461:0) | 167 | 492 |
| struct list_head.prev (BTF 45461:1) | 167 | 490 |
| struct .counter (BTF 54:0) | 158 | 409 |
| struct .counter (BTF 228:0) | 48 | 109 |
| struct hlist_node.pprev (BTF 42497:1) | 34 | 83 |
| struct seq_file.count (BTF 52225:3) | 30 | 65 |
| struct .val (BTF 120:0) | 27 | 44 |
| struct .val (BTF 121:0) | 25 | 41 |
| struct inode.i_mode (BTF 43314:0) | 21 | 33 |
| struct seqcount.sequence (BTF 52271:0) | 20 | 63 |
| struct hlist_node.next (BTF 42497:0) | 19 | 41 |
| struct callback_head.func (BTF 35487:1) | 18 | 23 |
| struct inode.i_atime_sec (BTF 43314:12) | 18 | 23 |
| struct inode.i_mtime_sec (BTF 43314:13) | 18 | 26 |
| struct inode.i_atime_nsec (BTF 43314:15) | 18 | 23 |
| struct inode.i_mtime_nsec (BTF 43314:16) | 18 | 26 |
| struct inode.i_op (BTF 43314:5) | 18 | 26 |
| struct inode.i_ino (BTF 43314:8) | 17 | 21 |
| struct mutex.first_waiter (BTF 46595:3) | 17 | 30 |
| struct rb_node.__rb_parent_color (BTF 50719:0) | 17 | 42 |

## Known readers and containing layouts

**49,624/133,359 recognized IR read sites map to exact BTF member spans**; 7,158 have alloca bases and 76,577 remain unresolved. The known read/write users cover 1,388 struct layouts, including enclosing structs for nested fields. **1,206 written member declarations have readers in a group with no known writer of that member.** Switching only writer groups would omit those known readers.

The [local aggregate supplement](LOCAL-LAYOUTS.md) matches3,663/10,399
debug variables to659 complete BTF root layouts across2,156 functions.
6,736 remain unresolved; pointer variables do not imply referent-layout use.
Joining local and by-value-containing types adds3,909 potential layout-update
pairs across1,907 functions beyond the earlier containment-expanded users.
These are nominal function/type obligations, including scalarized or
optimized-out debug values; they are not live stack objects or a complete
drain/migration set. The source-group sizes, measured cross-group call rate,
write declarations and co-write graph above are unchanged. Raw:
`results/m2-local-layouts-20261007.tar.gz`.

Reads include loads, atomic read-modify-write/compare-and-exchange and memory-transfer sources; writes use the same nominal field mapping. This is a partial access-user inventory, not the complete layout-user set required for switching: unresolved address uses, escaped-reference residence, ambiguous pointer loads, integer conversions, PHIs, indirect/ABI-erased call results, void-pointer payloads, unions, bitfields, dynamic offsets and assembly remain outside the resolved subset. Stack accesses lack a source-BTF root. Absence from the lists never permits excluding a function from migration/drain. The full field and containing-layout user lists are in the raw JSON.

## Nominal address-reference obligations

**92,271/247,229 recognized address-reference sites retain nominal containing struct declarations**; 16,299 have alloca bases, 138,659 remain unresolved. Combined read/write/address lists cover 1,627 layouts. 1,062 layouts have additional address-only functions: 24,005 function/layout pairs across 10,290 distinct functions would be omitted by the read/write lists alone.

Sites include GEP results, non-intrinsic call pointer arguments, returned/stored pointer values and pointer-to-integer inputs. A single instruction can contribute multiple sites; repeated sites do not multiply the function sets. Declared roots are potential update obligations even for negative/out-of-range constant offsets, without bounds or inference of an enclosing object. Nested byte positions add only known containing structs. Passing a pointer is not proof of layout-sensitive machine code or an actual escape; this conservative superset is not an exact migration-user set. It does not track every residence of a code/data address, stack layouts, sizeof-only constants or hidden assembly. No address record becomes a field write permission or source admission.

| Milestone layout | BTF ID | Known reader / writer functions | Nominal address / additional address-only functions | Reader / writer / address source groups |
| --- | ---: | ---: | ---: | ---: |
| struct file | 40520 | 385 / 54 | 575 / 177 | 70 / 25 / 92 |
| struct file | 40521 | 113 / 26 | 194 / 74 | 30 / 15 / 43 |
| struct inode | 43313 | 200 / 24 | 246 / 48 | 38 / 8 / 44 |
| struct inode | 43314 | 298 / 98 | 533 / 216 | 60 / 32 / 66 |
| struct pipe_buffer | 48807 | 13 / 5 | 9 / 2 | 3 / 2 / 3 |
| struct pipe_inode_info | 48815 | 25 / 5 | 38 / 10 | 4 / 2 / 6 |
| struct super_block | 53907 | 76 / 11 | 108 / 31 | 24 / 8 / 29 |
| struct super_block | 53908 | 169 / 36 | 260 / 86 | 36 / 11 / 47 |
| struct tty_ldisc | 57184 | 24 / 0 | 27 / 6 | 7 / 0 / 7 |
| struct tty_struct | 57279 | 167 / 50 | 236 / 57 | 17 / 11 / 20 |

## By-value containment and potential type-update sets

The source-BTF declaration graph has 4,709 struct/union records and 5,566 embedding member edges. 1,830 records have a transitive by-value container. Expanding nominal access/address users to those containers adds 260,157 potential function/layout obligations across 12,860 functions; 1,108 changed-layout candidates gain known users. Unresolved member declarations: 0.

Edges follow declared members through typedefs, qualifiers and nested arrays, including flexible-array element layouts. Unions are included as type dependencies without choosing an active arm or asserting that union migration is supported. Pointer members and arrays of pointers do not embed their referents. Identity is the pinned BTF ID, never the record name or folded LLVM type.

A change to an embedded layout can change containing offsets, stride, size or layout versions even for a function touching a different member. The report conservatively includes every known reader/writer/address user of every by-value container. It does not assert that every concrete edit changes every container, that those users are all layout-sensitive, or that the list is complete. Unresolved access sites, stack layouts, sizeof-only constants, assembly, live roots and escaped references remain open. Absence of a nominal user is never permission to publish mixed layouts; these sets grant no field authority or source admission.

| Milestone changed-layout candidate | BTF ID | Transitive containing records | Direct known / expanded known users | Additional users / required source groups |
| --- | ---: | ---: | ---: | ---: |
| struct file | 40520 | 0 | 575 / 575 | 0 / 92 |
| struct file | 40521 | 1 | 194 / 194 | 0 / 43 |
| struct inode | 43313 | 1 | 249 / 249 | 0 / 45 |
| struct inode | 43314 | 2 | 536 / 536 | 0 / 66 |
| struct pipe_buffer | 48807 | 0 | 15 / 15 | 0 / 3 |
| struct pipe_inode_info | 48815 | 0 | 38 / 38 | 0 / 6 |
| struct shmem_inode_info | 52878 | 0 | 0 / 0 | 0 / 0 |
| struct super_block | 53907 | 0 | 108 / 108 | 0 / 29 |
| struct super_block | 53908 | 0 | 260 / 260 | 0 / 47 |
| struct tty_ldisc | 57184 | 0 | 30 / 30 | 0 / 7 |
| struct tty_struct | 57279 | 0 | 236 / 236 | 0 / 20 |

| Most additional known users | BTF ID | Containing records | Direct known / expanded known users |
| --- | ---: | ---: | ---: |
| struct  | 64 | 423 | 0 / 8961 |
| struct  | 65 | 423 | 0 / 8961 |
| union  | 66 | 422 | 0 / 8961 |
| struct  | 54 | 584 | 2303 / 11052 |
| struct qspinlock | 50506 | 421 | 567 / 8961 |
| struct raw_spinlock | 50673 | 399 | 542 / 8871 |
| struct list_head | 45461 | 653 | 1716 / 8776 |
| struct optimistic_spin_queue | 47217 | 183 | 37 / 7047 |
| union  | 63 | 262 | 0 / 6979 |
| struct  | 228 | 360 | 2153 / 8409 |

## Potential code-address holders for switching

Read-only C++ census: 12,339 non-metadata initializer slots in 7,654 globals, plus 2,798 instruction operand sites; 11,392 distinct known target names. Compiler metadata slots reported separately: 275.

Instruction sites include 1,142 store/atomic/cmpxchg new-value sites, touching 195 known BTF callback member declarations. 334 store bases remain unresolved; 230 are alloca bases. 248 declared callback operand sites have no known target and an incomplete target set; 89 sites retain a known target seed but are incomplete. 88 sites involve encodings/arithmetic/aggregate forms. These are overlapping diagnostics, not a disjoint failure split.

Initializer leaf byte offsets follow LLVM struct/array layouts. Direct function aliases and acyclic PHI/select alternatives retain named targets, but unknown/cyclic alternatives never become complete. NULL assignments to nominal callback members remain visible. Code addresses passed as helper arguments or returned are potential escape sites, not proofs that a registration retains them. Integer/address arithmetic is recorded as an incomplete encoded reference. A single instruction may have several operands; the target reverse index lists all observed holders, not all runtime references.

No registered-entry or inverse-effect claim follows: assembly, unresolved copy flows, indirect loads, erased BTF callbacks, live instances and reference lifetimes remain unresolved. Const initializer slots are source declarations, not proof that runtime storage retains the initializer. Compiler metadata is excluded from runtime-holder counts. Alloca holders must be covered by call drain, not guessed as persistent bindings. The switch must still establish the full residence/lifetime and paired-registration obligations in [the switching design](../../docs/idioms/component-switching.md#registered-entries-and-effect-ledger).

| Instruction operand kind | Recorded sites |
| --- | ---: |
| call_argument | 1,640 |
| ptrtoint | 5 |
| return | 11 |
| store | 1,142 |

### Memory-copy declaration intersections

The LLVM intrinsic census records 2,123 transfers (1,801 memcpy / 322 memmove). 801 lengths are dynamic or exceed signed offset accounting. 23 sites intersect 199 declared code-address leaf spans; 0 are partial leaf copies. 159 intersections have a nominal BTF callback destination. These are byte-span observations, not executed copies or runtime target sets.

1,007 source bases and 1,347 destination bases are unresolved. All runtime copy target sets stay incomplete, even for full copies from constant globals. Dynamic lengths never inherit initializer names. Each raw row retains source/destination bases and offsets, length, volatility, overlap span and full/partial status. The reverse index adds copied declaration seeds separately from direct instruction operands; it does not invent ordinary-load targets, persistent bindings or registration inverses. Scalar callback-span recognition does not enumerate arbitrary callback regions.

| Copy holder | Source declaration | Bytes | Intersected address slots |
| --- | --- | ---: | ---: |
| `intel_pmu_init` | `intel_pmu` | 760 | 29 |
| `intel_pmu_init` | `core_pmu` | 760 | 21 |
| `init_hw_perf_events` | `pmu` | 320 | 18 |
| `amd_pmu_init` | `amd_pmu` | 760 | 17 |
| `n_tty_inherit_ops` | `n_tty_ops` | 136 | 12 |
| `intel_pmu_init` | `p6_pmu` | 760 | 10 |
| `p4_pmu_init` | `p4_pmu` | 760 | 10 |
| `p6_pmu_init` | `p6_pmu` | 760 | 10 |
| `tty_default_fops` | `tty_fops` | 272 | 10 |
| `unix98_pty_init` | `tty_fops` | 272 | 10 |
| `zhaoxin_pmu_init` | `zhaoxin_pmu` | 760 | 10 |
| `intel_pmu_init` | `knc_pmu` | 760 | 9 |
| `knc_pmu_init` | `knc_pmu` | 760 | 9 |
| `setup_userns_sysctls` | `user_table` | 448 | 8 |
| `setup_APIC_timer` | `lapic_clockevent` | 256 | 6 |
| `acpi_mp_setup_reset` | `__const.acpi_mp_setup_reset.info` | 56 | 2 |
| `register_pidns_sysctls` | `pid_table` | 112 | 2 |
| `__futex_wait` | `futex_q_init` | 136 | 1 |
| `futex_lock_pi` | `futex_q_init` | 136 | 1 |
| `futex_parse_waitv` | `futex_q_init` | 136 | 1 |
| `futex_wait_requeue_pi` | `__const.futex_wait_requeue_pi.q` | 136 | 1 |
| `register_refined_jiffies` | `clocksource_jiffies` | 208 | 1 |
| `setup_arch` | `clocksource_jiffies` | 208 | 1 |

| Most referenced known target | Initializer slots | Instruction operand sites | Copy seed sites | Holder functions / source groups |
| --- | ---: | ---: | ---: | ---: |
| `trace_event_raw_init` | 207 | 0 | 0 | 0 / 0 |
| `trace_event_reg` | 207 | 0 | 0 | 0 / 0 |
| `__put_task_struct_rcu_cb` | 1 | 120 | 0 | 102 / 27 |
| `__x64_sys_ni_syscall` | 104 | 0 | 0 | 0 / 0 |
| `events_sysfs_show` | 69 | 0 | 0 | 0 / 0 |
| `autoremove_wake_function` | 1 | 55 | 0 | 52 / 32 |
| `seq_read` | 49 | 0 | 0 | 0 / 0 |
| `seq_lseek` | 46 | 0 | 0 | 0 / 0 |
| `proc_dointvec_minmax` | 33 | 0 | 1 | 1 / 1 |
| `delayed_work_timer_fn` | 18 | 13 | 0 | 11 / 10 |
| `generic_file_llseek` | 31 | 0 | 0 | 0 / 0 |
| `events_hybrid_sysfs_show` | 30 | 0 | 0 | 0 / 0 |
| `__wrmsr_on_cpu` | 0 | 29 | 0 | 26 / 5 |
| `acpi_scan_drop_device` | 0 | 28 | 0 | 27 / 11 |
| `proc_dointvec` | 26 | 0 | 0 | 0 / 0 |

Raw: `results/m2-code-copy-census-20261007.tar.gz`; original structure inventory in `results/m2-switching-design-20261006.tar.gz`; matching IR/config/trace in [canonical inputs](canonical.json). Product-path partition analysis is C++; Python only parses the recorded trace, invokes tools and reports. This diagnostic supplies no admission evidence; the current closure headline is in [STATUS.md](STATUS.md).

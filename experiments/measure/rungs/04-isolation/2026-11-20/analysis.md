# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `c6426300d83284b1a41d6fc039ca20944912e017`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 6538240 B, 2026-11-20T20:18:05+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 176860424 B, 2026-11-20T20:17:53+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 5006336 B, 2026-11-20T18:26:03+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 153108960 B, 2026-11-20T18:25:57+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 31692 |
| compiled | 31692 |
| running_ebpf_from_boot | 31691 |
| verified | 20980 |
| live_replaceable | 29094 |
| native | 1 |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | native | network | True | 1 |  |  |  |
| boot | native | filesystems | True | 1 |  |  |  |
| boot | native | isolation | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| boot | aot | network | True | 1 |  |  |  |
| boot | aot | filesystems | True | 1 |  |  |  |
| boot | aot | isolation | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 20980 | 19094 | 19094 |
| trusted | 10711 | 10000 | 10000 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 3684 | 174 | R1 invalid mem access 'rcu_ptr_or_null_' | page_fault_oops; perf_trace_task_prctl_unknown; perf_trace_cpuhp_exit |
| offset_bounds | 1367 | 513 | value -17179869184 makes rdonly_mem pointer be out of bounds | phys_pud_init; bpf_tail_call_direct_fixup; add_sysfs_param |
| memory_bounds | 1358 | 563 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; process_scheduled_works; set_memory_uc |
| other | 907 | 123 | program of this type cannot use helper bpf_unspec#0 | phys_p4d_init; kernel_ident_mapping_free; flush_tlb_multi |
| program_context | 342 | 46 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 208 | 118 | recursive call from __nla_validate_parse() to __nla_validate_parse() | check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id; btf_native_pointer_word |
| stack | 87 | 32 | invalid size of register spill | __arg_track_join; intel_pmu_drain_pebs_icl; record_print_text |
| ownership | 75 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 63 | 20 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| memory_alignment | 23 | 5 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | uart_ioctl; folio_lock_anon_vma_read; __x64_sys_getdents |
| pointer_member_access | 23 | 9 | cannot access ptr member name with moff 0 in struct aa_policy with off 0 size 4 | trace_event_dyn_try_get_ref; trace_event_dyn_put_ref; d_add |
| loop_bound | 17 | 17 | infinite loop detected at insn 55 | tracing_wait_pipe; update_tracer_options; acpi_power_get_inferred_state |
| register_initialization | 5 | 3 | R2 !read_ok | hash_cands; verify_reserved_gdb; ext4_xattr_value_same |
| scalar_argument | 3 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |

Recorded entries by tier: trusted 8165 unknown 2547 verified 20980.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1967 |
| aot_outside_core_text | 21 |
| runtime_hang | 6 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |
| replacement | load_error:-524;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-524, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z/live/aot | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 29094 | HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector; I_BDEV |
| loading | missing_recorded_diagnostic | 10711 | IO_APIC_get_PCI_irq_vector; ____ip_mc_inc_group; ____sys_recvmsg |
| replacement | missing_same_image_transaction_receipt | 1988 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-524, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z/live/aot | 609 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The workload comparison observations are retained; output equality is not a measurement precondition.


## Relinked-image live publication, 2026-11-21

Live job1832 completed its retained transaction; job1859 and reproduced1879
returned1 because the reader used the old aggregate aot/run/transaction.json.gz
(returncode-22) even after defective1803 leaves were archived. Fixe68db7b855
makes the existing --live-raw path regenerate aggregates from the retained
leaves, without running another guest. Old aggregate files remain under
live-1803-defective-image/aggregates-before-rejoin-20261121/.

Queued publication1880/trial1795275858367271954 now reports the six numbers
31692 / 31692 / 31691 / 20980 / 29094 / 1. Number5 counts the measurement
framework's per-definition publication/restoration outcomes, not the loader's
entry counter. Its source is the relinked1832 AOT transaction:6685696-byte
bzImage, mtime1795245295036380412ns, at kernel c6426300d8. The corresponding
Native is5006336bytes, mtime1795211259818360614ns. The older attempt-start
observations above remain historical observations, not relink execution IDs.

The aggregate still returns-524 in both arms for an actual unavailable
operation; successful siblings retain their positive per-definition evidence.
Therefore1880 returns1 and live/runtime status remains failed: this is a
partial measured live result, not all definitions successfully replaced.
The column5 value29094 remains published rather than discarded by that
aggregate failure. Raw command capture is steps-usecase-rejoin-live1832-20261121;
all original leaves, the one failing batch and old1803 data are retained.

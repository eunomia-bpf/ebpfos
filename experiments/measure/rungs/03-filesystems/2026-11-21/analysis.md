# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261121T213315Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `c6426300d83284b1a41d6fc039ca20944912e017`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 6484992 B, 2026-11-21T21:32:58+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 168526568 B, 2026-11-21T21:32:47+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4842496 B, 2026-11-21T19:50:48+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 147080808 B, 2026-11-21T19:50:42+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 30738 |
| compiled | 30738 |
| running_ebpf_from_boot | 30737 |
| verified | 20539 |
| live_replaceable | 28132 |
| native | 1 |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | native | network | True | 1 |  |  |  |
| boot | native | filesystems | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| boot | aot | network | True | 1 |  |  |  |
| boot | aot | filesystems | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 20539 | 18664 | 18664 |
| trusted | 10198 | 9468 | 9468 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 3278 | 179 | math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed | page_fault_oops; perf_trace_task_prctl_unknown; perf_trace_cpuhp_exit |
| offset_bounds | 1375 | 514 | value -17179869184 makes rdonly_mem pointer be out of bounds | phys_pud_init; bpf_tail_call_direct_fixup; add_sysfs_param |
| memory_bounds | 1331 | 547 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; process_scheduled_works; set_memory_uc |
| other | 910 | 118 | program of this type cannot use helper bpf_unspec#0 | phys_p4d_init; kernel_ident_mapping_free; flush_tlb_multi |
| program_context | 324 | 44 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 202 | 109 | recursive call from __nla_validate_parse() to __nla_validate_parse() | check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id; btf_native_pointer_word |
| stack | 92 | 33 | invalid size of register spill | __arg_track_join; proc_task_name; intel_pmu_drain_pebs_icl |
| ownership | 74 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 66 | 20 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| memory_alignment | 25 | 6 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | uart_ioctl; folio_lock_anon_vma_read; __x64_sys_getdents |
| pointer_member_access | 21 | 8 | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | trace_event_dyn_try_get_ref; trace_event_dyn_put_ref; d_add |
| loop_bound | 14 | 14 | infinite loop detected at insn 55 | tracing_wait_pipe; update_tracer_options; acpi_power_get_inferred_state |
| register_initialization | 4 | 3 | R4 !read_ok | hash_cands; verify_reserved_gdb; ext4_xattr_value_same |
| scalar_argument | 3 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |

Recorded entries by tier: trusted 7722 unknown 2477 verified 20539.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1943 |
| aot_outside_core_text | 20 |
| runtime_hang | 6 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |
| replacement | load_error:-524;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-524, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261121T213315Z/live/aot | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 28132 | IO_APIC_get_PCI_irq_vector; I_BDEV; SEQ_printf |
| loading | missing_recorded_diagnostic | 10198 | IO_APIC_get_PCI_irq_vector; ____ip_mc_inc_group; ____sys_recvmsg |
| replacement | missing_same_image_transaction_receipt | 1963 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-524, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261121T213315Z/live/aot | 642 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The workload comparison observations are retained; output equality is not a measurement precondition.

Completed filesystems run, kernelc6426300d8, one persistent build:

| Stage | Job | Outcome |
| --- | --- | --- |
| build and differential boot | 1894 then1897 | Source membership fix314bdbf292; continuation boot rc0; four workload outputs/stderr and console match Native |
| one-object guest load | 1898 | trusted exit_rcu object; link/receipt0; published/restored1/1; no probe_loading or Invalid offset |
| normal verifier census | 1899 | 19batches/30738entry rows;20539 accepted; incomplete/budget/infrastructure outcomes retained |
| census publication | 1900 | retained reader rc0; no boot or guest replay |
| 8192MiB live guests | 1901 | queued make rc2; both transaction aggregates retain returncode-524; successful per-definition outcomes still published |

Live used split14 and5workers on the fixed workloads, without an image
rebuild. Its own image-inputs.json records AOT6484992B/mtime_ns
1795296778476572299 and Native4842496B/1795297597484510119. The Native
timestamp changed because census1899 rebuilt/relinked Native, after the earlier
boot comparison. Its worker.log has 2 CC, 8 LD and 0 AR lines (first tokens),
including `CC arch/x86/boot/compressed/misc.o`, `LD vmlinux.o` and compressed
kernel/setup links, followed by `BUILD arch/x86/boot/bzImage`; the maintainer
places the relink at 2026-11-21 21:46 UTC. The raw evidence is
`/workspaces/store/queue/job-1899/trials/1795297331204181211/worker.log`
(CC/LD lines242–17476, bzImage BUILD at17478). The PHONY `verified-inputs:
native ...` dependency reached the Native producer during what was intended
as a retained census. This was a rebuild contrary to the maintainer's
no-rebuilding instruction, not merely an observation timestamp refresh.
The archived03 set therefore contains the relinked Native. The original
boot's input observations remain historical and are not replaced; unchanged
file sizes do not establish full-image byte equality. No rebuild or measurement
replay was made to correct this record. The six measured cells above retain
their actual evidence and do not imply an unchanged Native across these stages.

The final AOT live-replaceable column is28132. Runtime/AOT aggregate entry
publication/restoration counters are28146/28132 respectively, with matching
restoration counters and publication/restoration errors0. Both aggregates
also retain pipeline_bugs1 and returncode-524 for
bpf_ebpfos_x86_wbnoinvd. The report's live_status/runtime_status remain
failed even though image-tiers status is passed; this is not an all-pass
transaction. The642 other definitions with missing publication records in
the affected transaction remain explicit in failure-classes.csv. No whole
live replay or extra image was made to hide the partial outcome.

The verified/trusted split in the table above uses the normal census labels;
it does not claim that each live load ran the verifier again. Successful
receipts without unique source-copy coverage retain that limitation. The
runtime during.txt comparison is recorded; the table supplies no matching
AOT during.txt observation. Manual load evidence remains in manual-load.csv
and its archived guest output. The conclusion is the six measured numbers
and these execution limits, with the frozen settings and counting definitions
unchanged.

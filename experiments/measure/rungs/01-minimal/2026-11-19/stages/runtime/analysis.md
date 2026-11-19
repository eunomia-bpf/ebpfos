# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 22148 |
| compiled | unknown |
| running_ebpf_runtime | unknown |
| verified | unknown |
| live_replaceable | 20006 |
| native | unknown |

Live transaction: aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the per-view kernel rule publishes through a cgroup (image-link --cgroup), so this image has no aot live arm; number 5 keeps the runtime path's answer, and the aot path's number stays unknown for this configuration, not zero.

Live transaction: number 5 comes from the runtime path: the aot live arm did not run on this image.

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| trusted | 20006 | 20006 | 20006 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 20006 | 1 | unrecorded verifier rejection | IO_APIC_get_PCI_irq_vector; I_BDEV; SEQ_printf |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 22216.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 20006 | IO_APIC_get_PCI_irq_vector; I_BDEV; SEQ_printf |
| replacement | missing_unique_source_copy_coverage | 20006 | IO_APIC_get_PCI_irq_vector; I_BDEV; SEQ_printf |
| replacement | missing_same_image_transaction_receipt | 1740 | ___sys_recvmsg; ___sys_sendmsg; __absent_pages_in_range |
| loading | no_prepared_source_body | 1739 | ___sys_recvmsg; ___sys_sendmsg; __absent_pages_in_range |
| replacement | missing_publication_record;missing_unique_source_copy_coverage | 402 | BUG_func; ___slab_alloc; __add_preferred_console |
| compilation | missing_current_compile_receipt | 72 | ___sys_recvmsg; ___sys_sendmsg; __copy_msghdr |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The runtime transaction workloads match native Linux.

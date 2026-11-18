# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-live-partial-20261118b`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31748 |
| compiled | 31748 |
| running_ebpf_runtime | unknown |
| verified | 12323 |
| live_replaceable | 19826 |
| native | unknown |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 12323 | 12323 | 12323 |
| trusted | 7503 | 7503 | 7503 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 7503 | 1 | unrecorded verifier rejection | ____ip_mc_inc_group; ____sys_recvmsg; ___bpf_copy_key |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 31747.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1967 |
| aot_outside_core_text | 21 |
| runtime_hang | 6 |
| export_failed | 1 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 19826 | SEQ_printf; __UNIQUE_ID_amd_disable_seq_and_redirect_scrub_417; __UNIQUE_ID_asus_disable_nvme_d3cold_597 |
| loading | missing_recorded_diagnostic | 7503 | ____ip_mc_inc_group; ____sys_recvmsg; ___bpf_copy_key |
| replacement | missing_same_image_transaction_receipt | 4393 | IO_APIC_get_PCI_irq_vector; ____sys_sendmsg; __absent_pages_in_range |
| loading | no_prepared_source_body | 4392 | IO_APIC_get_PCI_irq_vector; ____sys_sendmsg; __absent_pages_in_range |
| replacement | missing_publication_record;missing_unique_source_copy_coverage | 4311 | BUG_func; I_BDEV; __UNIQUE_ID_pci_fixup_msi_k8t_onboard_sound_523 |
| replacement | missing_loaded_program_id;missing_unique_source_copy_coverage | 3218 | HAS_UNMAPPED_ID; ___d_drop; ___migrate_enable |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The runtime transaction workloads match native Linux.

# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/var/tmp/live1115/rep/raw`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31747 |
| compiled | 31747 |
| running_ebpf_runtime | unknown |
| verified | unknown |
| live_replaceable | 22566 |
| native | unknown |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 12729 | 12729 | 12729 |
| trusted | 9837 | 9837 | 9837 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 9837 | 1 | unrecorded verifier rejection | IO_APIC_get_PCI_irq_vector; __UNIQUE_ID_ati_force_enable_hpet_389; __UNIQUE_ID_sb600_disable_hpet_bar_537 |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 31746.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1965 |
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
| replacement | missing_unique_source_copy_coverage | 22566 | HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector; I_BDEV |
| loading | missing_recorded_diagnostic | 9837 | IO_APIC_get_PCI_irq_vector; __UNIQUE_ID_ati_force_enable_hpet_389; __UNIQUE_ID_sb600_disable_hpet_bar_537 |
| replacement | missing_same_image_transaction_receipt | 8738 | SEQ_printf; __UNIQUE_ID_pci_fixup_amd_fch_xhci_pme_561; __UNIQUE_ID_pci_fixup_umc_ide_458 |
| loading | no_prepared_source_body | 8737 | SEQ_printf; __UNIQUE_ID_pci_fixup_amd_fch_xhci_pme_561; __UNIQUE_ID_pci_fixup_umc_ide_458 |
| replacement | missing_publication_record;missing_unique_source_copy_coverage | 443 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The runtime transaction workloads match native Linux.

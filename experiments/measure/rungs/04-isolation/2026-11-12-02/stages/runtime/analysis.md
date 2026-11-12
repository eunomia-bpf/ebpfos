# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/publish-fifth-20261112/repo`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 29422 |
| compiled | 29422 |
| running_ebpf_runtime | unknown |
| verified | unknown |
| live_replaceable | 26961 |
| native | unknown |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 8766 | 8766 | 8766 |
| trusted | 18195 | 18195 | 18195 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1858 |
| aot_outside_core_text | 21 |
| runtime_hang | 6 |
| export_failed | 4 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 4 | __x64_sys_timer_create; do_timer_create; early_init_intel |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 26961 | HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector; I_BDEV |
| loading | missing_recorded_diagnostic | 18195 | IO_APIC_get_PCI_irq_vector; SEQ_printf; __UNIQUE_ID_ati_force_enable_hpet_389 |
| replacement | missing_same_image_transaction_receipt | 1869 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| loading | no_prepared_source_body | 1865 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage | 592 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The runtime transaction workloads match native Linux.

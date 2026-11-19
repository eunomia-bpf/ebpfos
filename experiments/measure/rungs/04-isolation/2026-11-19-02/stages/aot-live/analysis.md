# Kernel measurement

Path: aot. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T031500Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31750 |
| compiled | 31750 |
| running_ebpf_from_boot | 31749 |
| verified | unknown |
| live_replaceable | 29145 |
| native | unknown |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| trusted | 31749 | 29145 | 29145 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 31749 | 1 | unrecorded verifier rejection | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 31749.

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
| replacement | load_error:-13;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-13, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261119T031500Z-liveparent/live/aot | 3 | amd_nb_has_feature; cache_get_priv_group; cache_private_attrs_is_visible |
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 31749 | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |
| replacement | missing_unique_source_copy_coverage | 29145 | HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector; I_BDEV |
| replacement | missing_same_image_transaction_receipt | 1989 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-13, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261119T031500Z-liveparent/live/aot | 613 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: failed. replacement transaction reported failures: returncode=-13, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261119T031500Z-liveparent/live/aot

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This stage failed; earlier completed snapshots remain available.

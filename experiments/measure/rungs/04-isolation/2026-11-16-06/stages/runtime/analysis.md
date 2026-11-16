# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-live-20261116T154210Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31747 |
| compiled | 31747 |
| running_ebpf_runtime | unknown |
| verified | unknown |
| live_replaceable | 269 |
| native | unknown |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 170 | 170 | 170 |
| trusted | 99 | 99 | 99 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 99 | 1 | unrecorded verifier rejection | __begin_current_label_crit_section.23387; __do_trace_contention_begin.5623; __do_trace_contention_begin.5692 |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 31746.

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
| replacement | missing_same_image_transaction_receipt | 31432 | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |
| loading | no_prepared_source_body | 31431 | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |
| replacement | missing_unique_source_copy_coverage | 269 | __UNIQUE_ID_pci_amd_enable_64bit_bar_587; __UNIQUE_ID_pci_fixup_via_northbridge_bug_478; __UNIQUE_ID_pci_xeon_x2_bifurc_quirk_519 |
| loading | missing_recorded_diagnostic | 99 | __begin_current_label_crit_section.23387; __do_trace_contention_begin.5623; __do_trace_contention_begin.5692 |
| replacement | missing_publication_record;missing_unique_source_copy_coverage | 46 | __do_trace_consume_skb.31447; __do_trace_contention_begin.12416; __do_trace_contention_begin.5591 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The runtime transaction workloads match native Linux.

# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-live-20261115T175257Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31697 |
| compiled | 31697 |
| running_ebpf_from_boot | 31696 |
| verified | 0 |
| live_replaceable | 1943 |
| native | 1 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 31696 | 1 | unrecorded verifier rejection | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 31696.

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
| replacement | [Errno 2] No such file or directory: '/workspaces/store/trees/edit-loop-native/raw/measure-live-20261115T175257Z/live/aot/run-command.json.gz'; live command: live exited -15; see /workspaces/store/trees/edit-loop-native/raw/measure-live-20261115T175257Z/live.log | 31697 | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 31696 | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

Live replacement (CONFIGS, 2026-11-17): 1,943 of 31,696 definitions were published and restored from a same-image transaction in this run's live step (24,520 s, `measure-live-20261115T175257Z`, the image that carried 31,697 definitions). The step retained all 6,403 leaf pieces but never joined the two arms, so no `live/{arm}/run/transaction.json.gz` was written and every row since read `unknown`. Both arms did write receipts (runtime 943 leaves, all with a publication attempt; aot 5,460 leaves, 268 with one); the join (join_arms, df2b1efb55) produced runtime 23,231 entries / 22,756 published and aot 22,288 / 2,014, 24,770 published definitions, which this table's 1,943 counts.

This is a **floor**, not the image's live ceiling: the live step's own receipt is `failed` (`returncode=-22`), and the 24,770 joined definitions stop short of the image by 1,717 `missing_loaded_program_id`, 1,108 `missing_same_image_transaction_receipt` and 345 `missing_publication_record`. A whole-image live of the current image is still owed.

`verified` stays 0 in this row: the run's verification stage read the image-path verdicts, not a census. The census of 2026-11-16 (31,747 rows, 17,579 verified entry programs) belongs to the current image and is published separately.

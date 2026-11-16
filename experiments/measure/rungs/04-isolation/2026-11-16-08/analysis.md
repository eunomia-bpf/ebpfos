# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/var/tmp/live1115/rep/raw`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31747 |
| compiled | 31747 |
| running_ebpf_from_boot | 31746 |
| verified | unknown |
| live_replaceable | 1943 |
| native | 1 |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| trusted | 31746 | 1943 | 1943 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 31746 | 1 | unrecorded verifier rejection | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |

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
| loading | missing_recorded_diagnostic | 31746 | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |
| replacement | missing_loaded_program_id;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-22, publication_error=0, restoration_error=0; see /var/tmp/live1115/live/aot | 16694 | HAS_UNMAPPED_ID; I_BDEV; __UNIQUE_ID_ati_force_enable_hpet_389 |
| replacement | missing_same_image_transaction_receipt | 9647 | BUG_func; IO_APIC_get_PCI_irq_vector; SEQ_printf |
| replacement | missing_publication_record;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-22, publication_error=0, restoration_error=0; see /var/tmp/live1115/live/aot | 3463 | __UNIQUE_ID_ich_force_enable_hpet_361; __UNIQUE_ID_ich_force_enable_hpet_365; __UNIQUE_ID_ich_force_enable_hpet_367 |
| replacement | missing_unique_source_copy_coverage | 1943 | __UNIQUE_ID_asus_disable_nvme_d3cold_597; __UNIQUE_ID_ich_force_enable_hpet_351; __UNIQUE_ID_ich_force_enable_hpet_355 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

Correction (CONFIGS, 2026-11-16 22:10 UTC): live_replaceable 1943 is published from the run this row points at (measure-live-20261115T175257Z, live step 24,520 s), whose 6,403 leaf pieces were retained but whose arms were never joined: no live/{arm}/run/transaction.json.gz was written, so the 2026-11-15-04 row and every later row carried no live number. Both arms' receipts exist (runtime 943 leaves, all with publication attempted; aot 5,460 leaves, 268 with publication), and the join (join_arms, df2b1efb55) produced runtime 23,231 entries / 22,756 published and aot 22,288 / 2,014, 24,770 published definitions. The measurement re-read that retained transaction with --live-raw; boot and the twelve other stages were re-read from the same raw. The image is 11-15's (31,697 definitions at the census of that day; 31,747 today), so this row states the image it measured, not today's.

What the number means: 1,943 of 31,746 definitions have a same-image transaction that published and restored them; the rest keep unknown, with causes (1,717 missing_loaded_program_id, 1,108 no transaction, 345 missing_publication_record). A trusted body met no verifier; the tier table says so.

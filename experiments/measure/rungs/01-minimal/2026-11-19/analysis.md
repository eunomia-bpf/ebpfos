# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z`.

Source record, in two separately scoped fields. `repository` is the checkout that published this report (`db8d0ff333`, the 09:20 re-publication of a 05:52 run), and `repository_role` says it is the publishing checkout, not the execution checkout and not the image producer; `execution_checkout` records that the checkout which ran this attempt is unrecorded, because none of the attempt's 5,380 command and receipt files carries a checkout identifier. `source_state_observation` holds what the tree's configuration-time record said, with its own time and scope: [source-state.json](source-state.json) is a later copy of the one shared `raw/source-state.json`, whose file time is about 0.24 s older than this attempt's first raw file. The exact earlier copy time was unrecorded. The current `observed_at` / `reviewed_at` values record a later comparison with the shared file; its original `mtime_ns` is a separate field, rather than an observation timestamp. That is ordering, not identity -- the tree rewrites that one path each time it prepares a configuration, and the attempt's 5,380 command and receipt files carry no checkout identifier, so nothing local names the checkout that ran it. Its `kernel` commit equals the gitlink recorded in `repository.commit` and at HEAD (`7538567c23`), which is consistency between the record and the commits, not a second observation witness.

Live transaction chronology, from the raw guests' own stamps: the runtime arm's 211 batch guests ran 05:53-06:12 and the aot arm's 10,320 guests ran 06:12-06:53, all inside this one attempt. Each aot guest recorded `link.rc 1` at zero loads (no `CONFIG_CGROUPS`), which is why the aot arm's rows are published as skipped with that reason. The published `live_replaceable 20117` sums `linked_entries` over the 211 runtime batch transactions (20,117); a separate runtime guest at 07:21 records the same 20,117 on its own.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

Later observations of mutable input paths, compared with the earliest retained raw timestamp (`2026-11-19T05:52:28+00:00`). The attempt wrote no `image-inputs.json`; that raw timestamp is not an attempt-start receipt, and time ordering alone does not establish which image was read:

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 4404224 B, 2026-11-19T05:52:18+00:00: mtime precedes the earliest retained raw timestamp; historical read identity remains unestablished by this comparison
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 110579552 B, 2026-11-19T05:52:11+00:00: mtime precedes the earliest retained raw timestamp; historical read identity remains unestablished by this comparison
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4146176 B, 2026-11-19T07:08:03+00:00: mtime postdates the earliest retained raw timestamp; these later observations do not recover the original read identity
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 124870864 B, 2026-11-19T07:07:57+00:00: mtime postdates the earliest retained raw timestamp; these later observations do not recover the original read identity

| Measure | Definitions |
|---|---:|
| definitions | 22217 |
| compiled | 22217 |
| running_ebpf_from_boot | 22216 |
| verified | unknown |
| live_replaceable | 20117 |
| native | 1 |

Live transaction: aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the per-view kernel rule publishes through a cgroup (image-link --cgroup), so this image has no aot live arm; number 5 keeps the runtime path's answer, and the aot path's number stays unknown for this configuration, not zero.

Live transaction: number 5 comes from the runtime path: the aot live arm did not run on this image.
Live transaction: the runtime arm set aside 1,689 of the 22,217 planned functions before loading -- 1 export failure (`bpf_ebpfos_x86_wbnoinvd`), 6 runtime hangs (`__folio_put`, `__mutex_lock_slowpath`, `console_lock`, `hrtimer_active`, `queued_write_lock_slowpath`, `unuse_temporary_mm`), 1,670 whose init text is retired, and 12 whose AOT body lies outside core text (`_stext`..`_etext`). `live/exclusions.json` in the attempt's raw directory (`/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z`) lists each one; `runtime_status: passed` describes the guests that did run, not the whole planned set. `definitions` still counts all 22,217 planned ones, so the exclusions leave that column untouched. The runtime arm's transactions name 20,540 distinct functions: the 22,217 planned, minus 1,677 of the 1,689 excluded, because 12 of the excluded (the ones whose AOT body lies outside core text) still appear in a runtime transaction. Of that covered set, number 5 reports 20,117 live-replaceable.


Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| trusted | 22216 | 20117 | 20117 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 22216 | 1 | unrecorded verifier rejection | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 22216.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 22216 | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |
| replacement | missing_unique_source_copy_coverage | 20117 | IO_APIC_get_PCI_irq_vector; I_BDEV; SEQ_printf |
| replacement | missing_same_image_transaction_receipt | 1677 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage | 423 | BUG_func; ___slab_alloc; __add_preferred_console |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

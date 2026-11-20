# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T201928Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 5436416 B, 2026-11-19T20:19:14+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 141422224 B, 2026-11-19T20:19:05+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4146176 B, 2026-11-19T07:08:03+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 124870864 B, 2026-11-19T07:07:57+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 26867 |
| compiled | 26867 |
| running_ebpf_runtime | unknown |
| verified | 19457 |
| live_replaceable | 24327 |
| native | unknown |

Live transaction: aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the per-view kernel rule publishes through a cgroup (image-link --cgroup), so this image carries no aot live arm; number 5 keeps the runtime path's answer and the aot path's number stays unknown for this configuration, not zero.

Live transaction: number 5 comes from the runtime path: the aot live arm did not run on this image.

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 19457 | 19457 | 19457 |
| trusted | 4870 | 4870 | 4870 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 4870 | 1 | unrecorded verifier rejection | ____sys_recvmsg; ___bpf_copy_key; ___d_drop |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 26866.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1830 |
| aot_outside_core_text | 15 |
| runtime_hang | 6 |
| export_failed | 1 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 24327 | IO_APIC_get_PCI_irq_vector; I_BDEV; SEQ_printf |
| loading | missing_recorded_diagnostic | 4870 | ____sys_recvmsg; ___bpf_copy_key; ___d_drop |
| replacement | missing_same_image_transaction_receipt | 1951 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| loading | no_prepared_source_body | 1950 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-22, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261119T201928Z/live/runtime | 589 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: failed. replacement transaction reported failures: returncode=-22, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261119T201928Z/live/runtime

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This stage failed; earlier completed snapshots remain available.

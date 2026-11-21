# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `c6426300d83284b1a41d6fc039ca20944912e017`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 6538240 B, 2026-11-20T20:18:05+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 176860424 B, 2026-11-20T20:17:53+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 5006336 B, 2026-11-20T18:26:03+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 153108960 B, 2026-11-20T18:25:57+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 31692 |
| compiled | 31692 |
| running_ebpf_runtime | unknown |
| verified | 29109 |
| live_replaceable | 29109 |
| native | unknown |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | native | network | True | 1 |  |  |  |
| boot | native | filesystems | True | 1 |  |  |  |
| boot | native | isolation | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| boot | aot | network | True | 1 |  |  |  |
| boot | aot | filesystems | True | 1 |  |  |  |
| boot | aot | isolation | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Live-replaceable by body tier (a trusted body met no verifier):

| Tier | Definitions | Live-replaceable | With a transaction |
|---|---:|---:|---:|
| verified | 29109 | 29109 | 29109 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| — | None recorded | — | — | — |

Recorded entries by tier: trusted 8165 unknown 2547 verified 20980.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1967 |
| aot_outside_core_text | 21 |
| runtime_hang | 6 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | load_error:-524;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-524, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z/live/runtime | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | missing_unique_source_copy_coverage | 29109 | HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector; I_BDEV |
| loading | no_prepared_source_body | 1973 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_same_image_transaction_receipt | 1973 | __absent_pages_in_range; __acpi_map_table; __acpi_osi_setup_darwin |
| replacement | missing_publication_record;missing_unique_source_copy_coverage;replacement transaction reported failures: returncode=-524, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z/live/runtime | 609 | BUG_func; ___gnet_stats_copy_basic; ___slab_alloc |

Result: failed. replacement transaction reported failures: returncode=-524, publication_error=0, restoration_error=0; see /workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z/live/runtime

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This stage failed; earlier completed snapshots remain available.

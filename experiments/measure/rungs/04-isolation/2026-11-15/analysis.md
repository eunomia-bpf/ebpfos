# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261115T024951Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31685 |
| compiled | 31685 |
| running_ebpf_from_boot | 31683 |
| verified | not measured here (see the limit below) |
| live_replaceable | unknown |
| native | 2 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 31683 | 1 | unrecorded verifier rejection | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |

Recorded entries by tier: pipeline_bug 1 verified 31684.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | export_errno_14 | 1 | futex_unlock_pi |
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 31683 | BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector |

Result: passed.

Limits: the image path takes every definition through the one trusted load (`runtime/link/image_link.c`, the forced `BPF_F_TRUSTED_KERNEL`), so the verifier runs nowhere on this path and no number here is a verification count: `verified` in the export's `loads.csv` is the plan word (`runtime/aot/image_export.c:51` reads `entries[i].tier`, and the plan maps "auto" to VERIFIED), written after a trusted load succeeded. This row therefore leaves `verified` empty, meaning not measured; a verify-only run publishes the real number. Also, installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

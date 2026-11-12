# Kernel measurement

Path: build. Stage: verification.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-live-20261112T013513Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 21327 |
| compiled | 21327 |
| running_ebpf_from_boot | unknown |
| verified | 7473 |
| live_replaceable | unknown |
| native | 2 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | export_errno_14 | 1 | futex_unlock_pi |
| loading | pipeline_bug_-524 | 1 | early_init_intel |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 13852 | BUG_func; IO_APIC_get_PCI_irq_vector; SEQ_printf |

Result: verified.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

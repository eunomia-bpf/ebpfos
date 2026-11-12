# Kernel measurement

Path: build. Stage: compilation.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/publish-fifth-20261112/repo`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 29422 |
| compiled | 29422 |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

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
| — | None recorded at this stage | — | — |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| — | None recorded at this stage | — | — |

Result: compiled.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

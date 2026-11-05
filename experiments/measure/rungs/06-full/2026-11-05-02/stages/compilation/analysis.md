# Kernel measurement

Path: build. Stage: compilation.

Scope: Full configured C source cohort from IMAGE's completed Source0. This publishes compilation-stage fields only. IMAGE's sole preparation/A continuation remains active; no compilation, preparation, export, link or guest is repeated. Verification, boot, native placement and runtime/live publication are unmeasured here. These retained inputs are measured after NORULE completion, but are not a new post-removal/current-main build or a causal removal comparison.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-full-source-20261105`.

Definition image: `/workspaces/IMAGE-inputs/06-full/current/native-global-vars.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 27738 |
| compiled | 27738 |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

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

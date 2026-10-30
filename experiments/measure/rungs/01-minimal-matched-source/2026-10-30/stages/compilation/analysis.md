# Kernel measurement

Path: build. Stage: compilation.

Scope: Completed native24 matching configured-source compilation; all prepared full-LTO and non-LTO startup source modules, full native ELF C denominator. Upstream verification/export and AOT image not yet supplied. No startup-AOT tier rows are mixed into this compiler report.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-native24-source-compilation-20261030`.

Definition image: `/workspaces/rung1-inputs/01-minimal-matched/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 20579 |
| compiled | 20579 |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: compiled.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

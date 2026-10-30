# Kernel measurement

Path: build. Stage: definitions.

Scope: Completed original native preparation for this configuration. Source capture was incomplete; no compilation or verifier outcome is inferred. Fresh complete source build/compile is active through the main ladder recipe.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-native-stages-20261030/03-filesystems`.

Definition image: `/workspaces/measure-inputs/rungs/03-filesystems/vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 29651 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: definitions.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stage is published; unavailable later stages remain unknown.

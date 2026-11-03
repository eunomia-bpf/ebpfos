# Kernel measurement

Path: build. Stage: definitions.

Scope: Repaired Native2 cohort, same minimal configuration as canonical Native49/AOT51. ELF/DWARF and fresh inventory determine the C definition denominator; no count is copied from the canonical record. The full source producer is separate and not yet complete; unavailable later fields remain unknown. Same agent owns the mechanism repairs and this measurement.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-nums-rung1-repaired`.

Definition image: `/workspaces/nums-inputs/build/repaired-native/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 21236 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: definitions.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

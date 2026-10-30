# Kernel measurement

Path: build. Stage: definitions.

Scope: Configured C definitions; missing stage evidence remains unknown.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-staged-ladder-20261030/03-filesystems-measurement`.

Definition image: `/workspaces/measure-inputs/staged-rungs/03-filesystems/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 29653 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: definitions.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

# Kernel measurement

Path: build. Stage: compilation.

Scope: Rung3 Native36/AOT50 after complete matched-engine A and canonical B. Original module inventory, completed Source census and selected production-link tiers; real paired cumulative BusyBox, console/block, network and filesystem workload comparison. No Source/export/image build replay. Runtime and live replacement lack completed matching receipts and remain unknown.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-rung3-native36-aot50`.

Definition image: `/workspaces/IMAGE-inputs/03-filesystems-dynamic-matched/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 27387 |
| compiled | 27387 |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: compiled.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

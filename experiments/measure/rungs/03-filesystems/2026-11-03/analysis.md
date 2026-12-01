# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Rung3 Native36/AOT50 after complete matched-engine A and canonical B. Original module inventory, completed Source census and selected production-link tiers; real paired cumulative BusyBox, console/block, network and filesystem workload comparison. No Source/export/image build replay. Runtime and live replacement lack completed matching receipts and remain unknown.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-rung3-native36-aot50`.

Definition image: `/workspaces/rung3-inputs/image/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 27387 |
| compiled | 27387 |
| running_ebpf_from_boot | 27387 |
| verified | 744 |
| live_replaceable | unknown |
| native | 0 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

Completed stages, with the fixed six numbers:

| Stage | Definitions | Compiled | Running eBPF from boot | Verified | Live-replaceable | Native |
|---|---:|---:|---:|---:|---:|---:|
| Compilation | 27387 | 27387 | unknown | unknown | unknown | unknown |
| Build-time verification | 27387 | 27387 | unknown | 744 | unknown | 0 |
| AOT boot | 27387 | 27387 | 27387 | 744 | unknown | 0 |

Validation: the standard measurement command exited0. Its three real KVM native/AOT cycles match BusyBox, virtio console/block, network TCP/Unix, ext4/overlay/proc/sysfs output and console bytes. The per-definition CSV parts accompany each stage. The selected production-link tiers, rather than unselected export helper copies, supply preboot verification. Runtime and live replacement have no completed matching receipts and remain unknown. Canonical rung1 Native49/AOT51 is unchanged.

Retention: this run created only source inventory metadata under the one existing MEASURE build directory; no compiler, linker or image build was run. Inventory and raw command/status/KVM receipts remain retained. Shared RUNG2/IMAGE inputs are preserved for their consumers. The shared KVM runner removed this job’s temporary guest directory on completion; no other workstream’s scratch was removed.

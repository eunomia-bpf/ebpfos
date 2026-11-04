# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Rung4 completed corrected A and production full-manifest B. Original Native37 configured C definitions, retained inventory and corrected Source/export metadata; final linked AOT placement and real paired cumulative workload comparison. Missing runtime/live publication remains unknown. No Source, preparation, export or image link is replayed.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-rung4-native37-aot-20261104`.

Definition image: `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched/image/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 27953 |
| compiled | 27953 |
| running_ebpf_from_boot | 27953 |
| verified | 2811 |
| live_replaceable | unknown |
| native | 0 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

Completed stages, using the fixed six numbers:

| Stage | Definitions | Compiled | Running eBPF from boot | Verified | Live-replaceable | Native |
|---|---:|---:|---:|---:|---:|---:|
| Compilation | 27953 | 27953 | unknown | unknown | unknown | unknown |
| Build-time verification | 27953 | 27953 | unknown | 2811 | unknown | 0 |
| AOT boot | 27953 | 27953 | 27953 | 2811 | unknown | 0 |

Validation: the standard measure command exited0. One complete paired real KVM cycle matches BusyBox, virtio console/block, network TCP/Unix/virtio-net, ext4/overlay/proc/sysfs and cgroup/namespace workload stdout and stderr, plus exact console bytes. Raw boot/comparison.csv and boot/stderr-comparison.csv retain the comparisons. No Source, corpus preparation, binding, export or image link was repeated. Production canonical A/B receipts and the initial pre-guest B link failure remain with IMAGE.

The pre-B admission comparison was already published in bec2cc2e8a ([report](../2026-11-04/analysis.md)): 2811/27953 versus published rung2 2179/25877. Post-boot verification agrees with that completed admission stage. Different configuration/engine inputs prevent same-input causal attribution. Canonical rung1 Native49/AOT51 is unchanged; corrected rung3 remains separate.

Retention: only the existing inventory metadata remains in the one MEASURE build directory; no MEASURE compiler/image outputs were created. Raw DWARF/commands/statuses and paired KVM results remain retained. The shared guest runner removed its temporary staging on completion; no foreign scratch or shared IMAGE inputs were removed. The completed SourceIR archive restore-before-stage1-retry rule is unchanged; this run invoked no stage1 retry.

Conclusion: rung4 now has completed compilation, admission and matching AOT boot measurements. Placement is not a call witness for every function. Runtime publication, live replacement and restoration remain unknown and need their own matching evidence.

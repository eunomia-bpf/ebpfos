# Kernel measurement

Path: runtime. Stage: live.

Scope: Separate LIVEAOT extended startup configuration and Linux-source scalar execution control. Full configured ELF denominator; no all-source rung completion or causal comparison to native24.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-live-source-20261030`.

Definition image: `/workspaces/LIVEAOT-inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 21629 |
| compiled | unknown |
| running_ebpf_runtime | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: failed. [Errno 2] No such file or directory: 'results/measure-live-source-20261030/live/native/run/before.stderr.gz'

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This stage failed; earlier completed snapshots remain available.

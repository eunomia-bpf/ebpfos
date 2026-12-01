# Kernel measurement

Path: runtime. Stage: runtime.

Scope: Native24/source matching set; supplied startup compiled bodies only; full configured ELF denominator; stage metrics remain unknown where receipts are missing.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-staged-runtime-matched-20261030`.

Definition image: `/workspaces/rung1-inputs/01-minimal-matched/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 20579 |
| compiled | unknown |
| running_ebpf_runtime | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: failed. runtime exited 1; see results/measure-staged-runtime-matched-20261030/runtime.log

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This attempt does not establish running-image coverage; the failed stage remains with its owning workstream.

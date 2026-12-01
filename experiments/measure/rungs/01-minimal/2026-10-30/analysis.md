# AOT measurement

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-startup-aot-20261030/01-minimal`.

Scope: the supplied image contains the startup-module class, while the denominator covers C definitions in the configured image. Compiler receipts for the other source modules have not been supplied. The native arm completed its workloads; the AOT arm produced only BIOS boot text and no guest-completion marker. IMAGE owns this early-boot failure. This is not a completed all-source rung.

Definition image: `/workspaces/rung1-inputs/01-minimal/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 20580 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: failed. boot exited 1; see results/measure-startup-aot-20261030/01-minimal/boot.log

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This attempt does not establish running-image coverage; the failed stage remains with its owning workstream.

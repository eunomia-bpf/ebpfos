# AOT measurement

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-startup-pic-aot-20261030/01-minimal`.

Scope: this completed milestone covers the startup-module class, while the denominator covers C definitions in the configured image. Compiler results for the other source modules are still pending, so the compiled total remains unknown. Native counts describe bodies kept in this image, not compiler rejections. The running startup bodies are trusted; this supplies no verifier safety claim or completed all-source rung.

Definition image: `/workspaces/rung1-inputs/01-minimal/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 20580 |
| compiled | unknown |
| running_ebpf_from_boot | 3 |
| verified | 0 |
| live_replaceable | unknown |
| native | 20577 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired KVM workloads match; the table describes this image only.

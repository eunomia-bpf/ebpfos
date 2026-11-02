# Kernel measurement

Path: build. Stage: compilation.

Scope: Rung 1 Native49/AOT51 retained matching cohort; C definitions in each configured ELF, excluding assembly and compiler aliases. Original source scratch is absent; the existing compile-source command reconstructs a census under the retained compiler profile using the shared cache. This is a new compilation census, not restored original per-function receipts or a clean original compiler snapshot. The completed v6 export and AOT51 images are reused; no compiler, verifier, exporter or image is rebuilt. Runtime inputs are reconstructed from the same Native49 modules and retained compiler profile with the final v6 backend; the original per-function BPF inputs were absent.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-nums-rung1-native49`.

Definition image: `/workspaces/VERIFIER-inputs/rung1-current/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 21236 |
| compiled | 21236 |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: compiled.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

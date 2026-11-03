# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Rung2 Native42/AOT45 matching network cohort after passing canonical A and B. Fresh module inventory, original completed Source census and actual completed export provide stage evidence; configured C ELF/DWARF definitions exclude assembly and compiler aliases. Runtime/live controls have no completed matching receipt and remain unknown. No Source, exporter or image build is replayed here.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-nums-rung2-native42`.

Definition image: `/workspaces/IMAGE-inputs/02-network-current-v6/aot-inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 25877 |
| compiled | 25877 |
| running_ebpf_from_boot | 25877 |
| verified | 2179 |
| live_replaceable | unknown |
| native | 0 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

Preboot stages (D, C, R, V, L, N): compilation = 25877, 25877, unknown, unknown, unknown, unknown; verification = 25877, 25877, unknown, 2179, unknown, 0. The paired boot reports the six values above. No runtime or live control has a completed matching receipt.

The production-link selected tiers own the verification corpus. An initial diagnostic used every export batch row, including unselected trusted helper copies, and yielded 2172. Its snapshot remains at results/measure-nums-rung2-native42/unselected-helper-diagnostic/. Resuming with the selected tiers makes preboot verification and the embedded AOT placement table agree at 2179. No verifier, denominator, tier rule or measurement command was changed. RUNG2 implemented the passing image; this agent measured it.

# Rung 1: full source-backed AOT boot

## Question

Can the minimal configuration's complete compiled corpus be loaded and exported by the upstream verifier/JIT at build time, linked in place of its native bodies, and booted in KVM with the same configured output as native Linux?

## Setup

The matching oracle is Linux 7.1.8+ Native49, captured under `/workspaces/VERIFIER-inputs/rung1-current` from kernel `2145f9d7f175faab45921609747a2d2a9bf5f246` with the recorded shared drafts. Its native object, optimized full-LTO IR, separate startup C modules, BTF and configuration belong to the same capture. This is not a clean-source snapshot claim. The configuration enables BusyBox userspace, virtio console and block devices; networking starts at rung 2.

The existing UNITS source command completed with the matching compiler profile and `/var/tmp/ebpfos-source-cache`. Its completed source and preparation were reused. The final all-root binding reemitted retained load IR with the qualified v6 backend, SHA256 `14cafa4f78b1f0696804665d8b840bedc70b4d77b29780714bb42137d3b12c39`. The constant-user packager repair is `1f475108cf`; the generic native-frame/address repair is `ea9c570143`, and the BTF line-record repair is `5adb71385c`. No function-specific fallback or completed-source replay was used for these repairs.

The production exporter ran against Native49, including the trusted tier after ordinary verifier refusals. The complete final aggregate is `/workspaces/VERIFIER-inputs/rung1-current/aot-inputs/full-export-line-info/manifest.json`. The existing `tools.aot.build` production Kbuild/objtool link consumed that aggregate in `/workspaces/VERIFIER-inputs/build`, producing AOT51. The existing `test_rung_aot_boot_matches_native` ran both images with KVM, host CPU, four virtual CPUs and 2048 MiB RAM. Actual commands, statuses and raw guest outputs are under `results/rung1-minimal/native49-frame-memory/`; its `function-check.json` records the manifest consumed by the completed link.

## Results

| Operation or comparison | Result | Recorded wall time |
|---|---|---:|
| Complete retained-corpus v6 binding | Pass | 550.197 s |
| Complete KVM load/export and final aggregate publication | Pass | 900.930 s |
| Production AOT link | Pass | 167.069 s |
| Existing AOT/native boot function, including link | Pass | 181.224 s |
| Native49 and AOT51 guest launch | Both exit 0 | — |
| BusyBox pipeline | Both exit 0; `EBPFOS\n1\n2\n3\n` | — |
| Virtio block check | Both exit 0; `/tmp/block-head: OK\n2048\n` | — |
| Captured virtio console | Both `EBPFOS-VIRTIO-CONSOLE` | — |
| Focused packaged native-sequence and frame/line-info units | Pass | 1.27 s |
| Existing compile-to-load recipe integration unit | Pass | 0.15 s |

The boot comparison is `function-check/boot-01-minimal/comparison.csv`; per-arm exit codes, stdout and kernel versions remain compressed beside it. `bind-status.json`, `export-status.json`, `function-check/link-01-minimal/0-status.json` and `aot-status.json` record the production stages. The sole continuation completed with exit 0 in 1632.366 s. TEST independently acknowledged the actual complete A/B result and populated its canonical rung-1 inputs from these exact passing artifacts in `fe796f3dd52c84394985e8d7029e63b49f0db48a`. No duplicate qualification guest was needed for that handoff.

## Limits

This is a finite functional boot comparison, not a proof of every Linux execution path or static admission of trusted bodies. Assembly and actual backend/JIT emission failures retain their declared native boundaries. The complete configured corpus was supplied through production preparation/export/link; no selected-body image substitutes for it. Rung 1 does not exercise network traffic.

Earlier failures remain distinct. Native32 exported and linked but its AOT41 image panicked on incorrect direct-self-call relocation targets; those inputs and raw failures remain historical. The initial Native49 AOT50 failed before console output: a real KVM early-boot diagnostic established a startup GDT operand using the wrong frame base. The v5 full retry then exposed duplicate BTF line offsets and was deliberately stopped after the real load refusal; it supplied neither a final aggregate nor a boot result. The final v6 run is the passing cohort. The frame, transfer-address and BTF fixes apply generically and are described in the compiler PoCs, rather than masking these failures with per-function exceptions.

## Conclusion

Rung 1's complete source-backed AOT image boots in KVM and matches Native49 on its configured BusyBox, block and console outputs. Its root configuration now points coherently to the passing Native49/AOT51 cohort, while preserving Native32 history. The next required comparison is rung 2 with a newly matched current network oracle and the same qualified compiler route.

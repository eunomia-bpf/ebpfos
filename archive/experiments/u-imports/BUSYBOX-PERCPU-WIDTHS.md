# BusyBox typed per-CPU widths, 2026-10-03

The U machine pass now lowers side-effecting 64- and 16-bit `%gs` reads and
16-bit `%gs` writes through the stock current-CPU BTF helper (154). The
resulting loads and stores are volatile. The existing pointer and alignment
checks still apply; a source without a typed current-CPU pointer remains
unmapped. No kernel or verifier change was made.

Clang/LLVM 18.1.3 built the pass, and `opt` verification on extracted
`__schedule` and `switch_mm_irqs_off` IR confirmed the typed volatile
operations. Four generated machine forms changed: 710, 819, 844, and 860.
The full set used the same 993 selected functions, matching image (SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`),
image-derived KOperation IDs, bindings, and pinned non-U passes as the prior
run. Both real four-vCPU KVM batches reached `F_GUEST_END`.

| Matching-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior full run | 161/993 | 61/993 |
| Typed per-CPU widths | 161/993 | 61/993 |
| Change | **0** | **0** |

The first preflight blocker moved for 117 selected roots; five cleared
preflight. All five then failed BPF object emission. Three reached LLVM's
unsupported `__multi3` in `native_sched_clock`; one reached another x86
inline-assembly form and one hit an LLVM opcode error. `schedule` now stops
in `switch_mm_irqs_off`; `vfs_write` reaches an atomic compare-exchange
closure blocker. The pipe-write slice remains 4/16 compiled and 1/16
admitted. No newly affected root reached guest loading.

Raw coverage, generated form table, compiler logs, and guest logs:
`results/u-busybox-percpu-widths-20261003/full/`. Intermediate bitcode,
assembly, and guest initramfs copies were removed. The counts are for
synthetic-entry load probes, not live BusyBox replacement. Arena compatibility
provides isolation, not verifier admission.

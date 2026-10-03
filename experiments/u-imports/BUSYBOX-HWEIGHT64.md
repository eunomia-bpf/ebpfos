# Hweight64 alternative lowering, 2026-10-03

The machine importer now lowers the exact x86 `__sw_hweight64` / `popcntq`
alternative to LLVM `ctpop.i64`. It removes the paired `rsp` register read
and write only after checking their uses and the asm signature. The form
occurs at 121 sites and was the first unmapped form for ten BusyBox roots.
The rule changes no verifier semantics or limits.

The complete 1,021-function matching-image run used Clang/LLVM 18.1.3 and
stock Linux 7.1.8 in two real four-vCPU KVM guests. The image SHA-256 is
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
Both guests reached `F_GUEST_END` and QEMU exited 0. Source snapshots,
inputs, and selection match the saved control except for the two changed
machine importer files. All 1,021 coverage rows retain the same BPF and
verifier status.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 147 | 21 |
| Hweight64 lowering | 147 | 21 |
| Change | 0 | 0 |

All ten first-blocked roots still contain other unmapped forms in their
direct-call closures, so none newly reaches BPF compilation. The pipe-write
slice remains 3/16 compiled and 1/16 admitted. These are standalone
synthetic-entry loads, not composed BusyBox-path execution. Arena compat
isolation is not verification.

Raw coverage, form table, source snapshots, BPF objects, and guest logs:
`results/u-busybox-hweight64-20261003/full/`; saved control:
`results/u-busybox-preempt-thunk-20261003/final/`.

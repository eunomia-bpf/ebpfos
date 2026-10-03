# Typed fentry verifier entry, 2026-10-03

The generic F unit pass can emit `fentry/<target>` with the target's pointer
and up-to-64-bit integer arguments read from the tracing context. The census
runner selects it with `--entry-mode fentry`; `syscall` remains the default.
Fentry loads omit the L1 component flag because this is a stock tracing
program admission check. The wrapper preserves the copied target body. No
program was attached or executed in place of its native function.

The paired full-set runs use all 1,021 BusyBox-executed function names, one
kernel image and linked IR from pinned kernel `860ca4a0b403a18c` with config
SHA-256 `b4443ef57542ef49`. Image SHA-256 is
`5bc2b071cd0681c8d62aab540f74bfb4a3422e7b2738a25330a8367f27230a16`;
IR SHA-256 is `98bbd67f5df8f4e6ed1809a25ee6c3856c2168c689e95d6ab74f56189fa4b02e`.
Both use Ubuntu Clang/LLVM 18.1.3 and the same 37-form operation table
(`4f1aa18c7c09`), compiler passes, and real four-vCPU KVM guest loader.

| Entry mode | BPF objects | Stock-verifier admissions |
| --- | ---: | ---: |
| syscall control | 163 | 51 |
| typed fentry | 160 | 17 |
| either mode, by function name | **163** | **56** |

The generic typed entry adds five admissions over the same-image control:
`vruntime_eligible`, `can_vma_merge_left`, `can_vma_merge_right`,
`is_mergeable_anon_vma`, and `tracefs_d_revalidate`. Compiled count changes
by **0**; verified count changes by **+5**. Raw coverage and guest logs:
`results/r-fentry-20261003/matched-syscall-control/` and
`results/r-fentry-20261003/matched-merged-full/`.

The prior image's 163/52 census is a separate binary and linked IR. Its one
additional admission, `prep_compound_page`, rejected in the rebuilt image
with `verifier_invalid_access`; the paired 51-to-56 comparison avoids mixing
those image outcomes. Typed fentry admission does not establish composed L1
execution or semantic equivalence to the native function.

# Assembly batch

[WK's last completed run](../wk-whole-kernel/STATUS.md),
`wk-20261009T212020Z`: **13,893/20,965 compiled; 2,829 own-body admitted;
2,602 closure-complete**. These counts do not yet measure the current rule.
WK owns the only full-image compilation/admission run.

All **120 real assembly rows** were lifted together:
**34 lifted / 47 weak C-body alias obligations / 39 unavailable**.
The final comparison gains `rep_stos_alternative` and loses no bodies. SC owns trampolines.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Prove register upper halves from configured native MC callers, retaining conservative proofs for inactive original CALLs; bind a configured lone CALL when its only metadata is fixed alternatives | **0 newly admitted; WK pending.** `rep_stos_alternative` now lifts (all 11 callers prove zero upper AX bits), then normal WK codegen rejects its aggregate return (V). No body regressions. Exception/jump-label metadata still prevents direct call rebinding | **1,024 separate native/eBPF KVM pairs, zero differences**, full AX values after narrow input constraints, ADD/ROR/XOR and direct calls. Canonical stock load; execution on the existing L1 image. Nine configured-CFG/register and ten batch host controls pass |
| RDMSR/WRMSR, Linux exception type 1: preserve fault registers/flags and execute the original decoded fixup | Two prior scoped own-body admissions: `rdmsr_safe_regs`, `wrmsr_safe_regs`. Full WK delta pending | 1,024 separate native/eBPF KVM pairs, zero differences: 256 stable reads, 256 restored TSC_AUX writes, 512 actual faults; AX/DX, CF/ZF and original 32-bit error assignment |
| LOCK AND/OR/XOR8: prove the containing word from original scalar accesses, including plain GEPs and RMW/CMPXCHG | One prior canonical scoped admission (`speculation_ctrl_update_tif`); ten new compilations / zero losses in 145 first failures. Full WK delta pending | 1,024 separate native/eBPF KVM pairs, zero differences; byte offsets, immediate/register masks, unchanged neighboring bits |

Current evidence: `results/p-caller-configured-20261010.tar.gz` (120-body
comparison, scoped WK aggregate-return failure, native caller facts, KVM family
and controls). The temporary `__clear_pages_unrolled` regression was fixed
before committing. Baseline KVM-family helpers both failed on unbound upper AX;
current helpers lift and their configured calls bind directly. No additional
kernel call sites rebind under the configured feature set. This is one
instruction-family test, not execution of the kernel store helper.

Matching L1 kernel: `fa4111f7e`; WK can select
`--kernel-build .build/p-wrmsr-measured-20261009` (BTF `vmlinux`, image
`arch/x86/boot/bzImage`, SHA256 `d728d6d66c2d`). This image has no native
oracle. Stock verifier semantics and limits are unchanged.

Previous evidence: `results/p-msr-default-20261009.tar.gz`,
`results/p-wrmsr-20261009.tar.gz`, `results/p-narrow-proof-20261009.tar.gz`.
[Core hubs](HUBS.md): nullable pointers need V; GS needs U; observed fault
outputs with unbound incoming registers need P7 context. Warning MSR
handlers and execution stack/frame state remain open. No P-owned body
admission regression appears in WK's latest run. All-eBPF boot is untested.

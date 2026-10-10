# Assembly batch

[WK's last completed run](../wk-whole-kernel/STATUS.md),
`wk-20261009T212020Z`: **13,893/20,965 compiled; 2,829 own-body admitted;
2,602 closure-complete**. These counts do not yet measure the current rule.
WK owns the only full-image compilation/admission run.

All **120 real assembly rows** were lifted together:
**33 lifted / 47 weak C-body alias obligations / 40 unavailable**.
The final comparison has zero gains and zero losses. SC owns trampolines.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode Linux alternatives before reconstructing the MC CFG; retain reachable exception edges, including multiple entries into shared recovery code; discover ABIs from original and configured CALLs. Distinguish a source RET from the compiler's appended helper return | **0 newly admitted; next WK delta pending.** Both previous MSR admissions remain admitted in scoped WK checks (213/188 BPF instructions). ABI discovery now reaches `rep_movs_alternative` and `rep_stos_alternative`; instruction recovery and incoming AX state still block their bodies | **1,024 separate native/eBPF KVM pairs, zero differences**, JMP/Jcc and arithmetic with original unreachable RDMSR/UD2 bytes. Canonical stock load; execution on the existing L1 image. Actual faults untested. Six CFG/ABI, ten batch and eight MSR host controls pass |
| RDMSR/WRMSR, Linux exception type 1: preserve fault registers/flags and execute the original decoded fixup | Two prior scoped own-body admissions: `rdmsr_safe_regs`, `wrmsr_safe_regs`. Full WK delta pending | 1,024 separate native/eBPF KVM pairs, zero differences: 256 stable reads, 256 restored TSC_AUX writes, 512 actual faults; AX/DX, CF/ZF and original 32-bit error assignment |
| LOCK AND/OR/XOR8: prove the containing word from original scalar accesses, including plain GEPs and RMW/CMPXCHG | One prior canonical scoped admission (`speculation_ctrl_update_tif`); ten new compilations / zero losses in 145 first failures. Full WK delta pending | 1,024 separate native/eBPF KVM pairs, zero differences; byte offsets, immediate/register masks, unchanged neighboring bits |

Current evidence: `results/p-configured-cfg-20261010.tar.gz` (120-body
comparison, scoped WK admissions, KVM family, source snapshots and controls).
Broader host controls: 57/68 pass; the same 11 GS-binding failures occur in
both compiler versions. The temporary ABI and inline-RET regressions were
fixed before committing. Canonical execution returns `-524` (unsupported);
its successful stock load and execution failure are retained separately.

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

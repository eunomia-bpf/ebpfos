# Assembly batch

[WK's last completed run](../wk-whole-kernel/STATUS.md),
`wk-20261009T212020Z`: **13,893/20,965 compiled; 2,829 own-body admitted;
2,602 closure-complete**. WK owns the only full-image compilation/admission run;
these counts do not yet measure this repair. No P-owned admission regression.

All **120 real assembly rows** were processed together:
**34 lifted / 47 weak C-body alias obligations / 39 unavailable**;
zero body gains or losses. SC owns trampolines.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Ignore inert exception records on configured NOPs/internal direct branches; resolve linked MC branches using virtual PCs and executable sections | **0; WK pending.** `rep_movs_alternative` passes the stale JMP record and reaches its real faulting REP MOVSQ, which needs its own descriptor | **1,024 separate native/eBPF KVM pairs, zero differences**: selected replacement JMPs decoded from linked ELF extents, 32/64-bit arithmetic and flags. Canonical stock load. Eleven configured-CFG/register and ten batch host controls pass |

Evidence: `results/p-inert-ex-20261010.tar.gz` (120-body comparison, linked-ELF
KVM family, negative controls and first failed attempts). The frozen WK lifter
rejects both family bodies; the current lifter compiles and loads them. This
executes configured control flow, not faulting REP MOVSQ.

Core hubs: `sized_strscpy` needs V's nullable-pointer rules; `_prb_read_valid`
needs U's GS semantics; `copy_from_kernel_nofault` needs GS and bound incoming
fault-result state (P7). `rep_stos_alternative` remains lifted with a normal
aggregate-return codegen barrier (V). Execution stack/frame state remains P7/P8.

Execution image: existing L1 `fa4111f7e`,
`.build/p-wrmsr-measured-20261009/arch/x86/boot/bzImage`; matching BTF `vmlinux`
in that directory. Verifier semantics and limits unchanged. All-eBPF boot
and BusyBox remain untested. Prior evidence: `results/p-caller-configured-20261010.tar.gz`,
`results/p-msr-default-20261009.tar.gz`, `results/p-narrow-proof-20261009.tar.gz`.

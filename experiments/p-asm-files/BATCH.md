# Assembly batch

[WK’s last completed run](../wk-whole-kernel/STATUS.md): **13,893/20,965
compiled; 2,809 own-body admitted; 2,584 closure-complete**. Its next
admission run is pending. WK owns the only full-image run.

All **120 real assembly rows** were lifted together:
**33 lifted / 47 weak C-body alias obligations / 40 unavailable**,
two gains and zero losses from the previous overlay. SC owns trampolines.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC RDMSR/WRMSR, Linux exception type 1: preserve registers and flags on fault, execute the original decoded fixup | Two scoped stock own-body admissions: `rdmsr_safe_regs` (213 BPF instructions), `wrmsr_safe_regs` (188), through WK's normal compilation/load pipeline. Full WK delta pending | 1,024 separate native/eBPF KVM pairs, zero differences: 256 stable reads, 256 TSC_AUX writes restored afterward, 512 faults. Full AX/DX, CF/ZF, original 32-bit error assignment. Eight MSR host controls pass |
| MC WRMSR, Linux exception type 10: write `-EIO` to the encoded error register, preserve other registers and flags, follow the original recovery CFG; one opcode descriptor | 0 measured; WK pending. Nine new compilations / zero losses among ten first failures. Seven scoped loads stop at unresolved `__do_trace_write_msr`, two at `__do_trace_read_msr`, before body checking. `check_msr` progresses to type 8 warning policy | 1,024 separate native/eBPF KVM pairs, zero differences: 512 TSC_AUX writes restored afterward, 512 invalid-MSR faults; full AX/DX/error, CF/ZF and success XOR. Matching L1 stock admission; separate native guest, one CPU. Three WRMSR, two RDMSR and 68 inline tests pass |
| LOCK AND/OR/XOR8: use the original 32/64-bit scalar access for the word proof through constant GEP offsets, including plain GEPs and RMW/CMPXCHG; retain byte flags and unchanged neighboring bits | One scoped own-body admission (`speculation_ctrl_update_tif`) on canonical stock Linux. Ten new compilations / zero losses in 145 first failures; nine loads stop at unresolved callees before body checking. Core gains include five LRU functions. Eight other failures progress to later byte operations, GS or CMPXCHG16B. Full WK delta pending | 1,024 separate native/eBPF KVM pairs, zero differences; GEP inbounds promises removed, preceding 32-bit RMW and following 64-bit CMPXCHG, all byte offsets and immediate/register masks. Canonical stock admission; execution on the existing L1 image. Five storage-proof controls and 67 inline controls pass |

Matching L1 kernel: `fa4111f7e`. WK can select
`--kernel-build .build/p-wrmsr-measured-20261009` (BTF `vmlinux`, image
`arch/x86/boot/bzImage`, SHA256 `d728d6d66c2d`). This image has no native
oracle. The separate native test image is
`.build/p-wrmsr-native-20261009/bzImage`, SHA256 `6e7383a3b8b1`.
The new separate native oracle is
`.build/p-msr-default-oracle-20261009/bzImage`, SHA256 `9e1cc0943697`.
Stock verifier semantics and limits are unchanged.

Broader current host controls: 57/68 pass; the same 11 GS-binding failures
occur before and after this rule (U's section-base work). No new failures.
Five ring-buffer/perf local-arithmetic bodies already compile on the matching
L1 with the existing rule; no duplicate rule was added.

RDMSR types 9/13 and WRMSR type 8 include warning policy and remain open. Recovery that
needs execution stack/frame or unbound incoming state remains open.
[Core hubs](HUBS.md): `sized_strscpy` still needs V’s nullable-pointer rule;
`copy_from_kernel_nofault` needs incoming fault-register state and U’s GS
semantics; `_prb_read_valid` needs U’s GS semantics. No P-owned admission
regression appears in WK’s last completed run. All-eBPF boot is untested.

Current overlay, two scoped stock admissions, MSR family KVM execution,
compiler comparisons and host controls: `results/p-msr-default-20261009.tar.gz`.
Previous overlay, ten same-input compiler comparisons, nine scoped stock loads,
family KVM execution and controls: `results/p-wrmsr-20261009.tar.gz`.
Previous overlay, 36 same-input compiler comparisons, scoped stock load,
family KVM execution and controls: `results/p-word-alignment-20261009.tar.gz`.
Previous overlay, 145 same-input compiler comparisons, ten canonical KVM loads,
family execution and controls: `results/p-narrow-proof-20261009.tar.gz`.
Previous overlay, 132 scoped compiler results, two same-image compiler comparisons,
family KVM runs, host controls and sources: `results/p-memory-logical-20261009.tar.gz`.
Previous RDMSR evidence: `results/p-rdmsr-20261009.tar.gz`.

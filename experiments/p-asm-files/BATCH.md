# Assembly batch

[WK’s last completed run](../wk-whole-kernel/STATUS.md): **13,893/20,965
compiled; 2,809 own-body admitted; 2,584 closure-complete**. Its next
admission run is pending. WK owns the only full-image run.

All **120 real assembly rows** were lifted together:
**31 lifted / 47 weak C-body alias obligations / 42 unavailable**,
with no gains or losses from the previous overlay. SC owns trampolines.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Word-atomic alignment: transfer an existing source access's alignment through plain constant GEPs; keep the same base, offset residue and control-flow obligations | 0 measured; WK pending. `__free_by_rcu` newly compiles / zero losses among 36 word-atomic first failures; its stock load stops at unresolved `do_call_rcu_ttrace` before body checking | 1,024 separate native/eBPF KVM pairs, zero differences: implicit/explicit LOCK XCHG32/64, every continuation reaches an aligned neighboring access, plain GEPs, old/final words and unchanged neighbors. Old compiler uses four opcode descriptors; new compiler uses LLVM atomics. Canonical stock admission; execution on the existing L1 image. 68 inline controls pass, including pointer CMPXCHG, negative offsets and unaligned/unrelated access controls |
| LOCK AND/OR/XOR8: use the original 32/64-bit scalar access for the word proof through constant GEP offsets, including plain GEPs and RMW/CMPXCHG; retain byte flags and unchanged neighboring bits | One scoped own-body admission (`speculation_ctrl_update_tif`) on canonical stock Linux. Ten new compilations / zero losses in 145 first failures; nine loads stop at unresolved callees before body checking. Core gains include five LRU functions. Eight other failures progress to later byte operations, GS or CMPXCHG16B. Full WK delta pending | 1,024 separate native/eBPF KVM pairs, zero differences; GEP inbounds promises removed, preceding 32-bit RMW and following 64-bit CMPXCHG, all byte offsets and immediate/register masks. Canonical stock admission; execution on the existing L1 image. Five storage-proof controls and 67 inline controls pass |
| MC memory AND/OR8/16/32/64: bind U’s existing unlocked opcode descriptors; preserve the exact byte footprint and only flags determined without rereading shared memory | No new image body compiled in 132 scoped first failures; two compile on matching L1 with both old and new compilers. 126 need narrow LOCK effects; six use U’s GS rules. WK admission delta pending | 1,024 separate native/eBPF KVM pairs, zero differences: all widths, register/immediate masks, overlapping and unaligned storage, constant flags and CF/OF; null and out-of-bounds stock-load controls reject. 18 file-body and three family binding tests pass |
| MC RDMSR, Linux exception type 11: clear full AX/DX, write `-EIO` to the encoded error register, follow the original recovery CFG; keep success instructions and flags; one opcode descriptor | 0 measured; WK pending. Nine of 13 first failures now compile; four next reach WRMSR. Nine scoped loads stop before own-body verification: eight unresolved `__do_trace_read_msr`, one `acpi_os_read_iomem` | 1,024 separate native/eBPF KVM pairs, zero differences: 768 successful stable-MSR reads, 256 faults; full registers/error and CF/ZF. Host controls cover overlapping registers, handler data, stack/frame registers and absent descriptors |

Matching L1 kernel: `c8e93c942`. WK can select
`--kernel-build .build/p-rdmsr-admission-20261009` (BTF `vmlinux`, image
`arch/x86/boot/bzImage`, SHA256 `579477198e1b`). This image has no native
oracle. The separate native test image is
`.build/p-rdmsr-native-20261009/bzImage`, SHA256 `ee255bd149a0`.
Stock verifier semantics and limits are unchanged.

RDMSR types 9/13 include warning policy and remain open. Recovery that
needs execution stack/frame or unbound incoming state remains open.
[Core hubs](HUBS.md): `sized_strscpy` still needs V’s nullable-pointer rule;
`copy_from_kernel_nofault` needs incoming fault-register state and U’s GS
semantics; `_prb_read_valid` needs U’s GS semantics. No P-owned admission
regression appears in WK’s last completed run. All-eBPF boot is untested.

Current overlay, 36 same-input compiler comparisons, scoped stock load,
family KVM execution and controls: `results/p-word-alignment-20261009.tar.gz`.
Previous overlay, 145 same-input compiler comparisons, ten canonical KVM loads,
family execution and controls: `results/p-narrow-proof-20261009.tar.gz`.
Previous overlay, 132 scoped compiler results, two same-image compiler comparisons,
family KVM runs, host controls and sources: `results/p-memory-logical-20261009.tar.gz`.
Previous RDMSR evidence: `results/p-rdmsr-20261009.tar.gz`.

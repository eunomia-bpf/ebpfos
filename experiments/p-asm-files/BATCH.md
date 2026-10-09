# Assembly batch

All **120 real assembly rows** were attempted together: **29 lifted / 47
weak C-body alias obligations / 44 unavailable**; **27/29** lifted bodies
compile. Static-call trampolines remain SC's lane.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Derive locked-memory alignment from dominating LLVM loads/stores; require proof for CMPXCHG | WK admission pending. Matched full-image MC replay: 372 additional sites lower, 614 unproved CMPXCHG sites retained; 107 functions leave nonempty inline assembly, 18 re-enter | 34 host controls pass; old compiler fails CMPXCHG regression. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-source-local-align-20261009.tar.gz`, `results/p-source-local-align-atomic-kvm-20261009.tar.gz` |
| Normalize one standalone MC LOCK prefix into its memory instruction for arithmetic, XADD and CMPXCHG | +0 replacements in the full prepared-image replay; WK admission pending, no rule acceptance claimed | 32 host controls pass; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission |
| Remove assembly-template recipes after MC rejection; retain unsupported instructions and require module assembly preparation | Pending WK's next full run. The full prepared-image replay retains 1,929 sites in 1,029 functions previously replaced by the fallback | No new opcode semantics. 31 host constraint tests pass; regression fails on the old compiler for guessed atomic alignment and shared unlocked bit updates |
| Frozen configured-image compiler, including the removed fallback | 14,464/20,965 original functions compile; full stock admission and closure-complete pending. Partial KVM records: 2,788 prepared objects, 625 named admissions including auxiliaries | Existing local arithmetic/exchange families: 1,024 separate native/eBPF KVM pairs each, zero differences; no rule acceptance claimed |
| Shared YMM shuffle scratch and SHA register aliases (previously committed) | +0 matched source admissions; 27/29 compile, eight admit | One representative per family: 1,024 native/eBPF KVM pairs each, zero differences |

LLVM 18.1.3. The removed fallback was actually executed, not merely present:
793 INC/DEC sites, 300 locked bit updates, 372 unlocked bit updates, 166
CMPXCHG, 135 XADD, 155 packed atomic recipes and eight other replacements.
It guessed alignment, split shared unlocked instructions into loads/stores,
and replaced five complete page-clear calls. The strict pass leaves these
instructions explicit rather than inventing their alignment or effects.
Whole-image MC replacements: 19,359 → 17,430; unresolved sites:
10,214 → 12,143. These are compiler diagnostics, not admission counts.

Evidence: `results/p-fallback-audit-20261009.tar.gz` (executed-template audit,
MC-only full-image replay, build commands, before/after regression and host
controls). Prefix normalization: `results/p-source-alignment-20261009.tar.gz`
and `results/p-lock-prefix-kvm-20261009.tar.gz`; the alignment trial in the
former archive was discarded and no alignment contracts were shipped. The frozen baseline remains active in
`results/p-mc-configured-20261008T233556Z/` and will compress its own outputs;
it uses matching U L1 descriptor BTF/image and still includes the removed
fallback. Its counts cannot establish MC-only compilation.
[Current canonical WK results](../wk-whole-kernel/STATUS.md).

Open core requirements: exception recovery for nofault copies and
`copy_mc_enhanced_fast_string`; CPU storage identity in `_prb_read_valid`
and `native_sched_clock`; P7/P8 task-stack context for `__switch_to_asm`.
`_raw_spin_lock` and `_raw_write_lock` now retain CMPXCHG until alignment
is proved or the configured image supplies a single-instruction unaligned
LOCK KOperation. The frozen baseline includes the unchecked CMPXCHG lowering.
SHA-RORX and BLAKE AVX-512 still exceed the unchanged BPF stack limit.
All-eBPF boot/BusyBox remains untested. Canonical IR/BTF/images are referenced.

Family evidence: `results/p-local-arithmetic-kvm-20261008.tar.gz`,
`results/p-local-exchanges-kvm-20261008.tar.gz`,
`results/p-shuffle-final-kvm-20261008.tar.gz`,
`results/p-sha-alias-kvm-20261008.tar.gz`.

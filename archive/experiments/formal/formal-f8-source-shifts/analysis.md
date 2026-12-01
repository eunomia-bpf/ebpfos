Can the existing source context summary prove a saved-IRQ restore expressed as `(flags >> 9) & 1`, while keeping invalid or unproved C shift counts unknown?

The source producer already retains the typed shift operands, computation precision, reads and actual update points. The previous context transfer leaves shifts unknown. `before-valid.log` reproduces the valid `shift_right_restore` failure: the unchanged C checker rejects `return obligations differ`. The assertion stops at the first positive case; this is not baseline evidence for all later controls.

The existing `scalarBits` transfer in `tools/componentizer/effects/derived_context_certificate.h` now uses LLVM `KnownBits::shl` and `KnownBits::lshr` when the expression explicitly records an unsigned left computation type. C promotes each shift operand separately. The count retains its own precision and recorded signedness; every represented count must be nonnegative and below the left computation width before LLVM transfer. No count is truncated or masked to the left width. This matters because LLVM can discard poison shift amounts: even a zero left value must remain unknown when the C count is unproved. Signed left shifts/right shifts and missing signedness remain unknown. The later existing destination conversion, including `_BitInt` precision, still applies.

The same rule covers ordinary expressions, compound stores/results, source helper parameters/returns and proved private scalar memory. Controls preserve IF through right extraction, left/right round trips, helper calls, private memory, narrow count types, zero shifts, the largest valid unsigned-long count and nonconstant bounded signed/unsigned counts. Negative narrow signed counts, a count equal to the left width, a wider integer count beyond that width, unbounded counts and a zero operand with an unproved count remain uncertain. Shifting the saved IF out of narrow storage actually loses it and fails the enabled assertion. A wrong source bit remains uncertain. Removing either unsigned expression evidence or count signedness prevents the supported restore proof. Unsafe source controls never execute.

Setup: LLVM/Clang 18, the unchanged production source-context observer, the existing production effects build command, the existing `source_irq_flag_reads` fixture and its existing guest serializer. Ordinary and observed LLVM equality passes. Reusable source, facts, type sidecars, LLVM and derived outputs remain under `/workspaces/VERIFIER-inputs/build/f8-shift-inputs/final/derived-obligations0`; guest source and the C metadata checker remain under its `guest` subtree. One workstream build directory is retained, and the effects tool is replaced in place. No superseded extra build directory or raw result was deleted.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline shift-based restore | Expected return mismatch, 3.93 s | `before-valid.log` |
| Final production effects build | Pass | `build-effects-final.log` |
| Source/context units | Pass, 28.99 s | `unit.log` |
| Real KVM metadata check | Pass, 11.72 s | `kvm.log`, `kvm/` |
| Existing Lean context/resource targets | Pass unchanged | `lean.log` |

Raw evidence is under `results/verifier-f8-source-shifts`. `before.log` predates correction of the fixture variant-list placement; the cited baseline uses `before-valid.log`. `first.log` and `build-effects.log` are earlier successful focused checks before the final zero-value/invalid-count and missing-count-type controls. Final unit and KVM checks use `build-effects-final.log` and passed before commit.

KVM uses retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`, SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. The guest executes the unchanged C context metadata checker, not source/Native/BPF shift bodies or physical flags/IRQ instructions. Missing-type and absence-of-proof checks are source unit controls. The unchanged Lean targets establish no new source/KnownBits/CFG/codegen correspondence theorem. No MC/lifter replay is claimed.

Limits: faithful Clang precision, signedness, conversions and reads, complete source calls/CFGs, private-memory footprints, Native effects, KnownBits and source-to-code correspondence remain premises. Lost scalar correlations remain conservative. This supplies no bounds, write authority, reference acquisition, saved-token ownership or complete lifetime/F8 proof. Physical entry contexts, matched `program_context` parity, new Native release-endpoint admission and whole-image gain remain open; graph cost is unmeasured. No kernel/gitlink, verifier/JIT, runtime checker, tier, budget, operation, pipeline, wrapper or ordinary executable path changed. No full suite, census, readback, audit or coverage run was performed.

Conclusion: unsigned shifts preserve only bits established for defined C counts through the existing source fact path; uncertain counts retain all feasible context outcomes.

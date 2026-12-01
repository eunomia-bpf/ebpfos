# Typed integer comparison facts

Question: can relational integer predicates retain provable source facts using the existing LLVM KnownBits domain, while preserving C conversions and unknown paths?

The existing source producer records integer `<`, `<=`, `>` and `>=` expressions with their actual Clang conversions, but the consumer treats their result as unknown. `before.log` reproduces `compare_gt_restore` rejecting with `return obligations differ` despite a saved IF bit masked to zero or 512. That first new positive stops the baseline; it does not exercise all later controls.

The existing `derived_context_certificate.h::scalarBits` now uses LLVM KnownBits signed or unsigned relational comparison transfers. Both converted operands must retain signedness and matching precision/sign. The C comparison result's `int` width is not an operand promotion rule. LLVM's optional result becomes the existing Boolean fact; an uncertain result preserves both CFG paths through the unchanged truth-edge binding. Missing signedness or unmatched converted operands remain unknown. This adds no custom arithmetic domain, relational environment refinement, evaluator pipeline, executable interpreter, module, tool, KOperation, runtime wrapper or ordinary executable call.

The existing IRQ fixture covers all relational operators for unsigned and signed converted operands, negative signed values, narrow integer promotion, signed/unsigned `_BitInt(10)` and wide `unsigned __int128` operands. Mixed-sign controls distinguish the variable's original signed declaration from Clang's actual unsigned comparison conversion. Valid conditions preserve original IRQ, including a source-helper call with bound saved flags. Unbound helper inputs still retain different off-entry returns; on-entry can only remain on. Unknown full-width unsigned or signed ranges remain conflicting. Wrong thresholds, unsigned conversion of negative values and narrowing away the IF bit still fail the enabled assertion.

A focused host control removes operand signedness from copied facts for the mixed-sign case and regenerates certificates through the production consumer. The unchanged C checker rejects their conflicting returns. This validates missing-fact conservatism; the altered artifact is not an eBPF verifier or source-body execution. Existing aliases, memory footprints, cleanup order, atomic effects, recorded contexts and resource lifetime invalidations remain in the focused tests.

Setup: LLVM/Clang 18, the existing production effects build command and retained source-context plugin. Source AST/CFG schema and ordinary executable code are unchanged. One build directory is `/workspaces/VERIFIER-inputs/build`; the consumer is replaced in place. Real x86-64 KVM uses the existing 2048 MiB guest package and retained Linux 7.1.8+ #5 `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`, SHA256 `0d2abf92a8daf9ab211fb2a61c5821a504ffbbf35630c054a58d6aff9ba33306`. Shared-source/configuration limits remain those of the context-domain report. Fixture kind and sleepability remain explicit assumptions.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline masked saved-flag comparison | Expected return-obligation rejection, 3.07 s | `before.log` |
| Existing production effects build | Pass | `build-effects.log` |
| Final focused source/context units | Pass, 25.24 s | `unit.log` |
| Final real KVM IRQ/resource metadata checks | Pass, 22.04 s | `kvm.log`, `kvm/` |

Raw output remains under `results/verifier-f8-integer-comparisons`. Baseline/final source, facts, types, derived certificates and ordinary/observed LLVM, plus altered signedness facts and guest checker sources/binaries, remain under `/workspaces/VERIFIER-inputs/build/f8-comparison-inputs`. Ordinary/observed LLVM equality passes. There were no superseded extra workstream build directories to remove and no raw results were deleted. Final focused units and KVM checks completed before commit.

KVM executes the unchanged C metadata checker only. No source/native/BPF comparison or IRQ/lock body, physical flags instruction, privileged CLI/STI, AOT execution or new eBPF verifier endpoint executes here. There is no kernel/gitlink, runtime checker, verifier/JIT, tier, budget, source producer or compiler-lowering change.

Limits: faithful typed Clang conversions, captured scalar reads, complete CFG/call/Native effects, private storage/alias proofs and MC/codegen correspondence remain premises. The existing immediate-STI model does not prove instruction-shadow behavior. Comparisons do not establish constraints for unknown entry values, general resource/scalar relational flow, pointer ordering, write authority, reference/token ownership, complete lifetime derivation, full F8 or whole-image gain. Unknown and unsupported values remain conservative; graph cost is unmeasured. No Lean run/new theorem, full suite, census, readback, audit or coverage measurement is claimed.

Priority check: no new verifier class or central regression is assigned to VERIFIER. MEASURE's matrix compilation remains active and complete full-source receipts are pending; whole-image program-context parity remains MEASURE-owned.

Conclusion: integer relational predicates now preserve facts justified by their actual converted operands in the existing KnownBits domain. Unknown ranges, missing signedness and invalid restoration conditions retain the unchanged checker's rejection.

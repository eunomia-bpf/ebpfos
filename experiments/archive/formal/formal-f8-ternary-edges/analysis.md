# Ternary source CFG truth edges

Question: can a source ternary restore saved IRQ state through the existing typed scalar and context graph, while unknown conditions retain every feasible path?

The existing source CFG records a ternary's typed condition but omits its true/false edge labels. The scalar domain already knows the saved IF bit, yet cannot associate that truth with a successor. `before.log` reproduces `ternary_restore` rejecting with `return obligations differ`. The first new positive assertion stops there; it does not validate all later controls. Retained baseline facts show `ConditionalOperator` with no `condition_edges`.

The existing `derived_source_cfg.h` truth-edge predicate now includes Clang's `AbstractConditionalOperator`, alongside its existing `if`, loop and logical short-circuit terminators. It retains the actual source successors and their true/false labels through the same serializer. The existing consumer still requires the edge binding to cover the actual successors and an existing KnownBits fact to prove condition truth before filtering. Unknown values keep every path. No scalar evaluator, graph limit, operation, tool, module, pipeline, runtime wrapper or ordinary executable call is added. Resource-flow joins remain independent of scalar feasibility; this is not a general relational resource solver or conditional-result evaluator.

The existing IRQ-flag fixture now uses actual source RFLAGS reads, CLI and STI through the same MC recognition and source-call composition. Direct helper-bound, reversed-arm, sequenced mutation, nested unknown-condition and loop forms restore original IRQ state. A deliberate toggle records the opposite output state and is accepted under that actual contract. The wrong-mask case retains incompatible returns, and an unbound helper's off-entry case still rejects; its on-entry case can only remain on. These controls check successor direction, captured condition reads and preservation of unknown paths. No permission or saved-state token is inferred from a function name or a flags read alone.

Setup: LLVM/Clang 18, the existing source-context production package rebuilt in `/workspaces/VERIFIER-inputs/build`, and the retained derived-obligations tool from the preceding production build. The solver and C checker are unchanged. Real x86-64 KVM uses the existing guest package with 2048 MiB and retained Linux 7.1.8+ #5 `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`, SHA256 `0d2abf92a8daf9ab211fb2a61c5821a504ffbbf35630c054a58d6aff9ba33306`. The prior image's shared-source/configuration limits remain those documented in the context-domain experiment. Fixture entry-kind/sleepability bindings are explicit assumptions, not physical dispatch inference.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline saved-state ternary | Expected return-obligation rejection, 3.43 s | `before.log` |
| Existing production source package | Pass | `build-source.log` |
| Final focused source/context units | Pass, 29.45 s | `unit.log` |
| Final real KVM IRQ/resource metadata checks | Pass, 18.26 s | `kvm.log`, `kvm/` |

Raw output is under `results/verifier-f8-ternary-edges`. Baseline/final source, facts, types, derived certificates and ordinary/observed LLVM, together with guest checker source/binaries, remain under `/workspaces/VERIFIER-inputs/build/f8-ternary-inputs`. One lane build directory is retained, tools are replaced in place, and no superseded extra build directory or raw result was deleted. Existing plain/observed LLVM equality checks pass. Final focused unit and KVM checks completed before commit. There is no new kernel/gitlink, verifier/JIT, runtime checker, tier, budget or compiler-lowering change.

KVM executes the unchanged C metadata checker only. The source/native/BPF IRQ and lock bodies never execute, and no privileged CLI/STI or AOT execution is claimed. The resource-alias guest also retains condition-release lifetime invalidation and unbound/overlapping-resource controls from the preceding change. Unknown-path and absence-of-certificate claims remain source assertions where no certificate exists; they are not unsafe guest-body execution or eBPF verifier admission.

Limits: faithful typed AST/CFG truth binding, complete calls and Native effects, scalar-read/private-storage correspondence, MC/codegen correspondence and existing immediate-STI modeling remain premises. Instruction-shadow behavior is not proved. General ternary result values, opaque GNU omitted-middle operands, source ownership/lifetime/reference domains, full F8 and whole-image gain remain open; graph cost is unmeasured. No Lean run/new theorem, full suite, census, readback, audit or coverage measurement is claimed. MEASURE retains whole-image program-context parity.

The published native-callee `E2BIG` handoff was checked first. Its shared generic fix already exists in SECTION's `cd88892a5`, with IMAGE's [actual-dispatcher integration report](../../../aot/a3d/rung1/dynamic-callees/analysis.md). This lane records that existing handoff in its owned status and adds no duplicate descriptor implementation or replay of the frozen export. That earlier evidence establishes trusted JIT export of the retained dispatcher, not syscall execution or a completed whole-image admission table.

Conclusion: proved ternary conditions now bind to their actual source CFG successors through the existing mechanism. Saved-state restores and explicit state changes have the expected contracts, while unknown masks and unbound helper values retain conservative rejection.

# Typed integer ternary result facts

Question: can integer conditional results preserve selected-arm or common known bits through the existing source context analysis, without inventing facts for conversions or unsupported values?

The preceding source CFG fix retains actual ternary truth edges, but `scalarBits` still treats every conditional result as unknown. `before.log` reproduces `ternary_value_restore` rejecting with `return obligations differ`. That first new positive assertion stops the baseline; it does not validate every later negative.

The existing `derived_context_certificate.h` KnownBits transfer now handles the existing typed conditional AST. A proved condition selects only its actual arm. An unknown condition intersects the converted KnownBits facts from both arms; missing or unsupported values remain unknown. Both paths retain their source CFG effects. The transfer uses captured integer reads and actual C result precision/sign/Boolean conversion, so an arm's later mutation cannot replace the earlier condition read. This extends source fact propagation, not executable-code interpretation. It adds no module, tool, pipeline, operation, runtime call or wrapper.

The existing IRQ fixture and guest serializer cover source-helper returns, local initialization, sequenced mutations, proved private helper stores, `_BitInt(10)` and Boolean conversions, and nested unknown choices whose arms share the IF bit. Valid restores preserve the original IRQ state. Unknown choices of IF-on versus IF-off retain incompatible returns. Narrowing 512 to an unsigned byte and mixed signed/unsigned `_BitInt(7)` conversion lose the IF bit and fail the enabled assertion. A selected signed arithmetic expression remains unsupported; the known false arm can still preserve IRQ-off. Existing lock, alias, unbound-load, cleanup, lifetime-invalidation and recorded-context controls remain in the focused tests. No permission or saved-state token comes from a name or flags snapshot.

Setup: LLVM/Clang 18 with the existing production effects build command, retained source-context plugin, one `/workspaces/VERIFIER-inputs/build`, and the existing guest package. Real x86-64 KVM uses retained Linux 7.1.8+ #5 `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`, SHA256 `0d2abf92a8daf9ab211fb2a61c5821a504ffbbf35630c054a58d6aff9ba33306`, with 2048 MiB guest memory. Shared-source/configuration limits remain those of the context-domain report. Fixture kind and sleepability bindings remain explicit assumptions.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline ternary result restore | Expected return-obligation rejection, 2.63 s | `before.log` |
| Existing production effects build | Pass | `build-effects.log` |
| Final focused source/context units | Pass, 22.10 s | `unit.log` |
| Final real KVM IRQ/resource metadata checks | Pass, 14.79 s | `kvm.log`, `kvm/` |

Raw output remains under `results/verifier-f8-ternary-values`. Baseline/final source, facts, types, derived certificates and ordinary/observed LLVM, together with guest checker source/binaries, remain under `/workspaces/VERIFIER-inputs/build/f8-ternary-value-inputs`. Existing ordinary/observed LLVM equality passes. Tools were replaced in place; there were no superseded extra workstream build directories to remove and no raw results were deleted. Final focused unit and KVM checks completed before commit.

KVM executes the unchanged C metadata checker only. No source/native/BPF IRQ or lock body, physical flags instruction, privileged CLI/STI, AOT execution or new eBPF verifier endpoint executes in this experiment. Rejection and absence-of-certificate controls are source assertions or metadata checker results, not unsafe body execution. There is no kernel/gitlink, verifier/JIT, runtime checker, tier, budget or compiler-lowering change.

Limits: faithful typed source AST/CFG/read capture, complete call/Native effects, proved private-storage bindings, MC/codegen correspondence and immediate-STI modeling remain premises. Instruction-shadow behavior is unproved. Unknown selected values, GNU omitted-middle opaque operands and independent resource-flow feasibility remain conservative. This adds no ownership, reference/lifetime or write-authority fact, general relational entry contract, full F8 proof or whole-image gain. Graph cost is unmeasured. No Lean run/new theorem, full suite, census, readback, audit or coverage measurement is claimed.

MEASURE's latest terminal whole-export failure is an unresolved string extern assigned to IMAGE/STORAGE in `7d38c4b40b`. The earlier native-callee descriptor budget already has its shared generic fix and IMAGE integration evidence; this change neither duplicates it nor replays frozen exports. Whole-image program-context parity remains MEASURE-owned.

Conclusion: typed conditional integer results now retain proved selected-arm and common-bit facts through the existing analysis. Conversions and unsupported selected values keep conservative results under the unchanged metadata checker.

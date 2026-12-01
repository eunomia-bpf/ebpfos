# Typed zero-index pointer identity

Question: can typed constant-zero pointer subscripting retain the same source object through the existing binder, while unproved indices, loads and overlaps retain their obligations?

The existing binder normalizes builtin address/dereference and member spellings, but leaves `p[0]` structurally unrelated to `*p`. `before.log` reproduces `zero_pair` as unresolved when acquisition uses `&p[0].guard` and release uses `&p->guard`. That first new positive assertion stops the baseline; it does not establish behavior for every later negative or the private scalar controls.

The existing `derived_resource_summary.h::bindResource` now rewrites a typed builtin element with pointer-valued base and integer constant-zero index to the existing unary dereference form. It uses the already bound operand, so caller arguments are not substituted a second time. Existing opposite-unary and member rules then handle addresses and selected fields. Unbound loads, copied parameter storage and pointer slots still require their existing proofs. Nonzero and unknown indices and array-object bases remain unresolved. Equality comes from the typed zero-index operation, never overlapping ranges. This is a binder extension, not an ownership, bounds, lifetime or write-permission grant. No module, tool, pipeline, evaluator, interpreter, KOperation, runtime wrapper or ordinary executable call is added.

The existing resource-alias fixture covers forward/reverse member forms, stable local aliases, nested source calls, global object addresses and a helper whose resource is its second argument. A nested caller verifies that argument positions are not replaced twice. Mixed-form duplicate acquisition still rejects `resource acquired while held`; release of another member fails `original caller context differs` in the unchanged C checker. Unknown/nonzero indices, a mutated pointer, an unbound loaded pointer, pointer-slot storage, a copied object parameter and an unknown call in the index retain no certificate. Packed partial union overlap remains `source resource storage overlaps`.

The shared binder also handles typed private scalar `slot[0]` loads/stores. The existing IRQ fixture preserves original IRQ through a private caller cell and source helpers. An actual zero write still loses the IF bit and fails the enabled assertion. The bare helper's off-entry case still retains incompatible returns, while its on-entry case can only remain on. Private storage, exact scalar type, pointer-use footprint and alias evidence remain required. Existing cleanup, atomic, conditional, recorded-context and continuous-protection controls remain in the focused checks.

Setup: LLVM/Clang 18, the existing production effects build command, retained source-context plugin and one `/workspaces/VERIFIER-inputs/build`. Source AST/CFG serialization is unchanged. Real x86-64 KVM uses the existing 2048 MiB guest package and retained Linux 7.1.8+ #5 `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`, SHA256 `0d2abf92a8daf9ab211fb2a61c5821a504ffbbf35630c054a58d6aff9ba33306`. Shared-source/configuration limits remain those of the context-domain report. Fixture kind and sleepability remain explicit assumptions.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline mixed zero-index/member spelling | Expected unresolved assertion, 2.12 s | `before.log` |
| Existing production effects build | Pass | `build-effects.log` |
| Final focused source/context units | Pass, 22.68 s | `unit-final.log` |
| Final real KVM IRQ/resource metadata checks | Pass, 21.78 s | `kvm.log`, `kvm/` |

Raw output remains under `results/verifier-f8-zero-index`. Intermediate `unit.log` correctly rejects `zero_wrong`; the generic unit loop initially lacked its new expected-negative entry. Only that test expectation changed before the final unit and KVM runs. Baseline/final source, facts, types, derived certificates and ordinary/observed LLVM, plus guest checker sources/binaries, remain under `/workspaces/VERIFIER-inputs/build/f8-zero-index-inputs`. Ordinary/observed LLVM equality passes. Tools were replaced in place; there were no superseded extra workstream build directories to remove and no raw output was deleted. Final focused tests completed before commit.

KVM executes the unchanged C metadata checker only. No source/native/BPF lock, pointer or scalar/IRQ body, physical flags instruction, privileged CLI/STI, AOT execution or new eBPF verifier endpoint executes here. Absence-of-certificate controls are host source assertions; they are not unsafe guest-body execution. There is no kernel/gitlink, runtime checker, verifier/JIT, tier, budget, source producer or compiler-lowering change.

Limits: faithful typed source/CFG facts, stable pointer proofs, complete calls/Native effects, private scalar/alias correspondence and MC/codegen correspondence remain premises. The existing immediate-STI model does not prove instruction-shadow behavior. General indices and array storage, unknown roots/loads, reference/ownership, complete lifetime derivation, relational entries and full F8 remain open. A zero-offset identity supplies no bounds or whole-image admission proof. Graph cost is unmeasured. No Lean run/new theorem, full suite, census, readback, audit or coverage measurement is claimed.

Priority check: no new verifier class or central regression is assigned to VERIFIER. MEASURE's matrix compilation remains active with full-source receipts pending; whole-image program-context parity remains MEASURE-owned.

Conclusion: typed constant-zero pointer selections now reuse the existing source resource and private-scalar mechanisms. The unchanged checker continues rejecting wrong ownership, duplicate acquisition and unsupported pointer/storage cases.

# Stable typed source pointer-return bindings

Question: can the existing source resource binder preserve a proved address through available helper returns, including private pointer-cell cleanup, while retaining ownership preconditions, releases and unknown callee effects?

The baseline leaves `return_pair` unresolved: its stable local pointer comes from a source helper returning its pointer argument. `before.log` reproduces that first positive assertion failure. It does not run every later negative assertion.

The existing `SourceResources` implementation now closes pointer-return facts alongside its current source binding analysis. It uses the existing call resolver, structural binder, source CFG and pointer-use footprint. Every exit path must cross an explicit return; every returned expression must bind the same canonical address with compatible source pointer type and stable inputs. Missing blocks, fallthrough, unavailable values, differing addresses and unsupported roots supply no relation. The finite closure handles nested returns and repeated uses of a call expression without a depth bound. Pure recursive return cycles receive no seed.

Call-result bindings retain the original caller's argument indices once. Locals initialized by those calls use the same binder; they do not substitute caller arguments again as callee arguments. Internal globals retain their defining unit. Actual source pointer types must agree, so an implicit void-pointer erasure does not create a typed return relation. Casts, mutated or escaped pointer inputs, global pointer loads, automatic storage and copied parameter storage remain unbound.

A returned pointer value loaded through a proved read-only private caller cell can bind through the existing slot/load distinction. The cell's address is not replaced by its initializer; the proved load supplies the value. Unbound borrowed loads retain unresolved resource kinds through member selection. The original pointer-use solver remains conservative about returned/escaped scalar storage; address identity does not revive private scalar-memory contents.

All actual callee actions still compose through the existing call graph. A source assumption retains its caller ownership requirement. An opaque call remains unknown even when the returned address is known. A helper that releases a lock before returning its address still invalidates continuous protection; reacquiring that address does not renew the original scope. The rule creates neither root ownership nor an acquisition/reference domain from pointer types or counters. No new module, classifier, interpreter, tool or pipeline was added.

Setup: LLVM/Clang 18, existing source/effects production build commands, extended existing alias fixture and the same KVM C-checker serializer. Existing global IRQ-sharing controls now pass through returned global addresses, including a file-local address that must remain separate from a same-spelled object in another unit. Inputs and baseline/final source, facts, types, LLVM, derived certificates and guest checker are retained under `/workspaces/VERIFIER-inputs/build/f8-pointer-return-inputs`. There is one workstream build directory and no superseded extra build directory to remove.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline helper-return resource | Expected unresolved, 1.85 s | `before.log` |
| Final source and effects production builds | Pass | `build-source-final.log`, `build-effects-final.log` |
| Source/context units with final copied-storage controls | Pass, 22.58 s | `unit-final-controls.log` |
| Real KVM alias and IRQ-sharing metadata checks | Pass, 21.13 s | `kvm-final-controls.log`, `kvm-final-controls/` |
| Existing Lean context/resource targets | Pass unchanged | `lean.log` |

Raw evidence is under `results/verifier-f8-pointer-returns`. Initial `build-source.log`/`build-effects.log` fail because LLVM 18 JSON Value has no `isNull()` method; the final build uses its kind API. `first.log` is an earlier focused candidate. `unit.log`/`kvm.log` precede the cleanup control, and `unit-final.log`/`kvm-final.log` precede the final pointer-slot-address controls; final claims use the controls logs above. No initial candidate was committed.

Positive controls cover direct pointer identity, returned member addresses, nested and same-address branching returns, global addresses, private loaded values, caller pointers in nonzero argument positions, source assumptions and cleanup through a returning helper. Wrong members and missing ownership reject through the common checker. Duplicate acquisition, differing returns, changed/escaped inputs, unbound loads, casts, void erasure, automatic/copied storage, missing returns, recursive cycles, unavailable callbacks and unknown effects supply no certificate. Release/reacquire retains lifetime invalidation and rejects. Existing scalar-memory escape, atomic, IRQ, cleanup, update-value, abstract-join, member and context controls remain checked. Ordinary and observed LLVM remain equal.

KVM uses retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`, SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. Guests execute the unchanged C metadata checker. They do not execute toy source/Native/BPF lock, cleanup, returned-stack-address or physical IRQ bodies. Unsupported cases' absence of certificates is a host assertion, not guest body execution. Existing Lean targets build unchanged, with no new return/type/CFG/private-load/call/code-generation correspondence theorem.

Limits: faithful source CFGs and return coverage, stable input/initializer and private-pointer proofs, exact body resolution, Native contracts and source-to-code correspondence remain premises. This is an address relation, not general reference acquisition, pointer bounds, write authority, saved-token ownership or full lifetime/F8 proof. More general return alternatives, mutable/loaded global values, casts and reference-valued APIs remain open. Physical entry contexts, matched `program_context` parity and whole-image gain remain MEASURE-owned; graph cost is unmeasured. No kernel/gitlink, verifier/JIT, runtime checker, tier, operation, budget, executable wrapper or ordinary call path changed. No full suite, census, readback, audit or coverage run was performed.

Conclusion: compatible same-address source returns now retain resource identity through the existing binder while callee effects and ownership/lifetime obligations remain intact.

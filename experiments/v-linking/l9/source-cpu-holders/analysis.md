# Source CPU getters in complete caller-holder publication

## Question

Can the shared compiler emit the complete discovered holder set when it contains a private CPU-pointer getter whose extern assembly operand has no global debug declaration?

## Setup

The readonly-table continuation found the changed getter's holders, but preparation stopped in ioctl holders at the original GS read. Retrying the existing production binding pass and BPF emitter first confirmed a real body-emission failure. The getter's return description, source/native task layout, per-CPU slot, native descriptor and instruction all matched. The descriptor's `bpf_kop_payload_id:0` tag was being mistaken for a callable contract, preventing the existing typed read binding.

The existing producer binder now distinguishes that exact encoding marker from argument/result contracts. Other codecs, parameter tags, value tags and flagged tags remain unmatched. Ordinary callable-signature classification is unchanged. The existing complete-getter recognizer is also reused for Source bodies in the KOperation-binding pass. It examines a temporary body through the shared upstream LLVM local simplifier, retaining the original Source instructions. Its actual return type supplies the same full layout comparison when Clang omitted the extern slot's debug declaration. It does not infer a pointer from downstream dereferences, a function spelling or integer width.

The ordinary assembly lowering then emits the already registered current-task operation. No new KOperation, helper wrapper, pointer checker, owner hook, reserved entry or NOP padding is added. Calls that do not match remain available to the normal compiler, verifier and JIT.

The existing getter control harness now tests Source holders alongside imported getters. It retains symbol, effect, type, section, linkage and metadata controls, and checks incompatible payload codecs and genuine callable tags. The descriptor-binding control remains the existing shared test. No host test registration is added.

Preparation uses `compile_components(...changed_members=['v_ops_constant_result'])` on the complete discovered catalog and unoptimized selected Source. This selects every holder of the member. The original allocated tables retain their Native identities, including the readonly getter table that defeated the earlier caller-only attempt. The existing atomic transaction now publishes both its standalone getter and all caller holders together.

KVM uses the retained Linux 7.1.8 #62 guest and its matching context-entry producer. The fixture uses `V_OPS_ARGUMENT_RESULT`, `V_OPS_NO_OWNER` and the existing function/table view controls. The loader is the freshly rebuilt shared-creator version from the preceding integration repair. Inputs are under `/workspaces/link-inputs/holder-pipeline`; raw commands, diagnostics and guest output are under `results/autobind-l9/holder-pipeline`.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Production emitter before repair | Reports an actual GS body-emission failure; complete-member publication stays unprepared | `source-prepare.log`, prior input `holder-pipeline/source-image/native.json` |
| Getters and source descriptions | Complete Source and imported getters pass; extra effects, wrong symbols/types/linkage and incompatible descriptor tags remain unmatched | `final-source-getters-unit.log`, `final-unit-command.json` |
| Shared instruction descriptor binding | Passes the existing ABI and retained-binding controls | `descriptor-bindings-unit.log`, `unit-commands.json` |
| Complete raw Source holder preparation | Emits all selected holders and completes preparation | `codec-source-prepare.log`, `prepared.json` |
| Complete transaction in KVM | Publishes every discovered holder, selects result 337 with the other method 49, and restores 37/49 | `kvm.log`, guest receipt and selected/restored check extracts |
| Mapping and lifetime controls | Original table address and Native bytes remain intact; table/code mappings restore; module unload succeeds | Same guest output directory |
| Existing focused direct-return transaction | Regression check retained separately | `direct-regression-kvm.log` |

The complete transaction KVM check passes in 10.37 seconds, and the existing focused direct-return transaction passes in 9.02 seconds. The final getter controls and existing descriptor controls pass under the shared Makefile lock; the final getter command record includes time queued behind TEST rather than a compiler-performance measurement. The standalone getter copy verifies. Raw Source caller/ioctl copies load in the trusted tier after real normal-verifier rejections: the caller's table call lacks the required non-NULL callable proof, and ioctl/native diagnostic arguments lack complete memory contracts. Those raw rejections remain in the receipt; this is not a claim of verification for those copies. The test checks actual rejection records for trusted loads rather than accepting a silent tier change.

## Limits

The transaction is complete for this supplied fixture's discovered holders and original compiler inputs. It is not a whole-kernel closure or coverage result. The type proof still requires a complete matching Source getter and Native descriptor; arbitrary pointer casts, effects and unknown contracts gain no authority. An optimized Source input that has already erased every getter body does not gain this new proof. The positive complete transaction deliberately retains its raw Source bodies.

The guest is retained, not a clean current-kernel build. The existing matching context-entry adapter remains, and this experiment does not establish the final whole-system instruction condition. The change reuses the existing single-instruction operation; no new runtime selection mechanism is introduced. The old optimized-Source focused transaction remains a separate regression input.

Preinitialized reused-work origin inheritance, mutable binding coherence and precise graph reclamation remain open. This closes the fixture's earlier storage and ioctl emission barriers without weakening the verifier, discarding holders or supplying an owner callback. L5 remains after L9.

## Conclusion

Complete Source getter proofs now reach the same typed instruction binding used by Native imports, and its payload marker no longer blocks emission. Every discovered holder in the fixture can participate in one real KVM publication and rollback, with verified and trusted verdicts recorded honestly.

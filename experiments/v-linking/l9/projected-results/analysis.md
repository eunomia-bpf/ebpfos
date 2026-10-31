# Callers that substitute a callee's incoming argument

## Question

Can the holder rule cover a Native caller that replaced a noinline callee’s result with the argument it passed, including when the Native call disappeared?

## Setup

Clang 18 compiles a public noinline function returning its incoming argument and an ordinary caller adding 30. The emitted Native IR marks the formal `returned`; its caller contains the addition and no call. The kernel-built fixture shows the same removal in machine code, while the callee retains its own stock tracing entry. An entry replacement alone therefore cannot establish this caller’s changed result.

The existing `native_constant_entry.h` module now shares its upstream LLVM local simplification between Native ABI comparison and return-dependency discovery. Analysis clones the original input body, runs the existing SROA/mem2reg/instcombine/CFG/DCE pipeline, inspects constant or incoming-argument returns, and removes the temporary body. A direct known return needs no simplification. All returns must name the same value; undefined and poison results do not establish the fact. This is a conservative ownership query, not a function emission or tier decision. The existing scalar/void Native ABI comparison keeps its original conditions.

The component reader computes the fact once per original input definition and follows the existing unit-qualified caller/inline graph. Both constant results and returned arguments use the same holder records. The existing host test keeps its registered parameter cases and exercises returned arguments inside its scalar behavior, alongside callback, header and intervening-caller controls. No host test registration is added.

KVM uses the existing operations fixture’s optional argument-result variant. Native `v_ops_constant_result(value)` returns `value`; the selected Source body returns `value+300`. The caller adds 30. The existing reader automatically includes that getter in the caller’s component. Its original table binding and function entry are published with the default per-view mapping; `V_OPS_NO_OWNER` remains enabled.

The guest is retained Linux 7.1.8 #62 with Ubuntu Clang/LLD 18.1.3 and the already-retained matching context-entry producer. Original/selected IR use the same configured C unit. The existing patched pahole v1.31 supplies the module’s allocated table VAR. Inputs are under `/workspaces/link-inputs/projected-results/`; exact commands and raw output are under `results/autobind-l9/projected-results/`.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Actual Native optimization | Public getter survives, but the Native caller has only its addition and no getter call | `native.ll`, `native-machine.log` |
| Previous constant-only reader | Misses the returned-argument caller dependency; focused assertion fails | `before-unit.log` |
| Updated holder discovery | Passes scalar/callback, returned-argument, intervening-caller, repeated-header and erased-body checks | `final-unit.log` |
| Central minimal-component regression | Passes; binding field coordinates and component packaging remain intact | Same focused unit log |
| KVM table and direct calls | Verified caller holder returns 337 while selected and 37 after rollback; the other method remains 49 | `kvm.log`, `kvm/image/run/controller.stdout.gz`, `restored.stdout.gz` |
| Mapping and identity | Table/code views are selected and restored; Original table address and Native entry bytes stay intact; module unload succeeds | `kvm/image/run/selected-checks.csv.gz`, `restored-checks.csv.gz`, `rmmod.rc.gz` |

The final focused unit run passes in 34.05 seconds, and KVM passes in 8.62 seconds. The existing receipt records the caller and its private getter as verified and records successful publication and restoration. No full suite or coverage command was run.

## Limits

The query describes constants and incoming arguments exposed by the existing local LLVM simplification. It does not derive arbitrary interprocedural expressions, output-memory effects or every compiler assumption. A separate pending readonly-table diagnostic still lacks the indirect caller edge when the original input uses a table load; this step does not resolve that edge. Caller ancestry remains conservative and can include a caller that did not substitute the result. It requires the original compiler inputs; it does not infer Native optimization facts from the changed Source version.

The test uses the retained guest’s context-entry producer, not a clean build of current kernel HEAD. The previously recorded current direct-entry publication failure remains a separate limit. Existing entry adapters mean this experiment does not prove the final whole-system instruction condition. This change adds analysis and fixture behavior, with no new binding dispatcher, reserved entries or padding.

Reviewing the existing workqueue path did not produce an allowed way to retain enqueue-origin selection for a reused object. That remains open along with mutable-holder coherence, complete graph release and full L9 acceptance. L5 remains after L9.

## Conclusion

Returned-argument substitution now uses the same generic holder mechanism as constant-return substitution. A real Native caller with its call erased can be republished as a verified Source holder, selected through its existing table and function mappings, and rolled back while preserving Native addresses and bytes.

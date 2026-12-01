# A provider name lookup missed a packed function alias

A report briefly claimed that the compiler could not reach `wake_up_var` because its diagnostic looked for a provider's representative symbol. The packer matched all aliases of the same function body. An absent representative name therefore did not establish an absent compiled function. [Dated correction](https://github.com/eunomia-bpf/ebpfos/commit/394cd2c0472870782d7c5ffb00bbce0c314b34b6).

## What happened

On 2026-09-19 [394cd2c0](https://github.com/eunomia-bpf/ebpfos/commit/394cd2c0472870782d7c5ffb00bbce0c314b34b6) withdrew the failed reachability lookup. Its TODO correction records the component in `component_identities`, `wake_up_var` in `llvm_function_aliases`, and a layout entry at 64827 with 44 canonical and 46 packed instructions. The traversal relation was absent because of the recognizer's volatility condition. These are attributed observations from the dated record; this review does not reconstruct or execute that request.

The retained [packer source](https://github.com/eunomia-bpf/ebpfos/blob/394cd2c0472870782d7c5ffb00bbce0c314b34b6/tools/component-gen/target_upstream_jit_request.py) explains the distinction. `canonical_functions` groups eligible code symbols by `(arena_offset, bytes)`, chooses a representative and retains every nonempty name as `aliases`, plus every component identity. The inlined-countdown projection constructs `owners_by_alias` over that complete set and separately looks up source relations and callees. Thus a representative-name query and the actual ownership lookup answer different questions. This source inspection does not establish that a missing traversal relation would be sound to add.

## Root cause

The diagnostic used the provider presentation field where the compiler used the complete alias set. It then conflated component reachability with relation availability. Inference: reducing several names for one emitted body to one display name created a false absence, while the actual missing semantic relation remained unresolved. [Recorded lookup error and correction](https://github.com/eunomia-bpf/ebpfos/commit/394cd2c0472870782d7c5ffb00bbce0c314b34b6).

## Options and trade-offs

Searching only the representative symbol is cheap but can miss Linux aliases. Using the same alias-to-owner relation as the compiler costs modest diagnostic effort and retains the actual emitted-body ownership; the old projection also rejects ambiguous owners/callees rather than guessing. Keeping component presence and source-relation availability as separate observations prevents a name repair from silently authorizing a control-flow change. Relaxing volatility or adding a timed exit may increase recognizer coverage or admission, but requires an independent Linux semantics argument; neither follows from a successful alias lookup. No execution speedup was measured by this correction. [Actual matching implementation](https://github.com/eunomia-bpf/ebpfos/blob/394cd2c0472870782d7c5ffb00bbce0c314b34b6/tools/component-gen/target_upstream_jit_request.py), [timed-traversal limits](timed-loop-truncation.md).

## Decision and rule location

The historical reachability claim was corrected in the TODO. The donor-assisted Python projection is retired; today's C++ compiler must preserve source function identity and effects through LLVM lowering and meet stock admission independently, under [design P1–P4 and Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md). The name-lookup defect is resolved in its recorded scope. Faithful traversal compilation remains open; the correction's proposed `mustprogress` driver was subsequently withdrawn as a termination argument. [Correction](https://github.com/eunomia-bpf/ebpfos/commit/394cd2c0472870782d7c5ffb00bbce0c314b34b6), [later withdrawal](https://github.com/eunomia-bpf/ebpfos/commit/5bd7f588a14eb3f5f6b01177649f78ef15c5d3d9).

## Notice it early

For a known source function, inspect its complete aliases, owning component and emitted extent using the compiler's own lookup; inspect the required relation separately. A positive membership result diagnoses this observed name mismatch, while the relation's semantic justification still needs review. [Original discriminating observations](https://github.com/eunomia-bpf/ebpfos/commit/394cd2c0472870782d7c5ffb00bbce0c314b34b6).

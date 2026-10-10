# A read-only address merge made local data look like a global callback effect

An address merged with a foreign pointer does not necessarily escape as writable callback storage. Conservatively counting every merge as escape can obscure real local data writes; excluding it without checking every use can instead hide a real effect. The compiler needs a bounded use analysis that keeps local and foreign storage facts separate. [Implementation](../../tools/componentizer/static_calls/indirect_calls.h).

## What happened

On 2026-10-10 commit `ae8123cf412a250a43385a2c4a9c0a7efaaf4235` corrected two direct local stores in `__static_call_update` that were classified as global callback effects because their addresses entered PHIs with list addresses. The complete merged use chains only loaded those addresses. Following each local alternative at a fixed offset changed two of 67 hub/update rows; the other 65 and all 804 core writer/pointer rows stayed unchanged. `results/sc-key-escape-20261010.tar.gz` retains `key-delta.json`, `updater.ll`, `uses.json`, `test.log` and `summary.json`. [Compiler analysis](../../tools/componentizer/static_calls/indirect_calls.h).

The public APIC key's visible IR users still did not prove exclusive access. Other binding and memory obligations prevented immediate closure gain; no stock admission or KVM gain was claimed in `ae8123cf`. These are source-effect classification results, not execution results. [Current obligations](../implementation.md), [inventory limits](source-census-authority.md).

## Root cause

The [private writing-helper continuation](../../experiments/sc-static-calls/PRIVATE-WRITER-EFFECTS-20261010.md)
finds the same loss of local-object confinement at a direct private call.
Among 604 scoped stores, 320 scratch writes and four helper writes can be
excluded after checking the helper's complete address uses, actual remaining
extent and scalar dependencies. A private name or `nocapture` attribute alone
does not supply those facts. Fifteen compiler controls retain captures,
unknown calls, implicit copies, callback transport and overrun refusals;
the native source bodies are unchanged. Raw
`results/sc-lifted-source-20261010.tar.gz` retains before/after queries and
failed/corrected builds. This supplies an effect classification only;
WK admission and KVM differential testing remain pending.

The [indexed-storage continuation](../../experiments/sc-static-calls/PRIVATE-INDEXED-EFFECTS-20261010.md)
recovers another 204 of the same 604 scoped writes. Constant offsets alone
rejected complete private byte buffers with bounded variable addresses.
Carry the source range at address formation and check the complete allocation
against every access width; a mask or loop endpoint alone is insufficient.
Thirteen compiler controls retain negative offsets, wide accesses, invalid
initial values, captures and code storage. Source bodies remain unchanged;
the raw `results/sc-private-indexed-effects-20261010.tar.gz` contains paired
queries and controls, including the initially unnamed control failure.
This classification leaves APIC/clock target sets open and supplies no
generated pointer authority or execution result.

The analysis treated a merged address as an escaping local object without distinguishing read-only observation of its local alternative. The correction carries a fixed local offset through approved uses while marking merged addresses as observers. It does not attach a local storage fact to any foreign alternative. This explains the recorded row delta; concluding exclusive object ownership from it would remain inference. [Analysis](../../tools/componentizer/static_calls/indirect_calls.h).

## Options and trade-offs

Rejecting every merge is cheap and conservative but retains false callback effects that can hide the actual binding frontier. Following fixed-offset read-only uses costs use-chain analysis and controls for writes, capture, code views, out-of-span access and inconsistent offsets. Treating all alternatives as private would simplify classification while losing source effects and violating design P2/P3/P5. The selected exclusion changes neither Linux accesses nor a verifier contract; no runtime performance improvement follows from a smaller inventory. [Design](../design.md#required-properties), [controls](../../tools/componentizer/static_calls/test_object_types.cpp).

## Decision and rule location

The local data-only classification in [indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h) now permits those read-only merges and refuses unsafe uses; [compiler controls](../../tools/componentizer/static_calls/test_object_types.cpp) cover the boundary. `ae8123cf` records the implementation and delta. Source inventories still carry the separate ownership obligation in [the design](../design.md).

## Notice it early

For a local store counted as a global callback write, inspect the full address-use chain and every merged alternative. Keep a before/after row delta and negative controls for a store through the merge, capture, changing offsets and code views. Expect unrelated writer rows to remain unchanged, as in the archived SC control; do not convert a local exclusion into foreign write authority.

## Related lessons

[Source inventories and ownership](source-census-authority.md), [value flow versus control dependence](value-flow-versus-control-dependence.md), [typed memory model](typed-memory-model.md), [zero-gain probes](zero-gain-probes.md).

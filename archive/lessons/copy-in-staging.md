# Per-call staging changed shared-object semantics

Copying a native object into verifier-friendly storage for each call, then writing it back, is not equivalent to operating on the original shared object unless alias, fault and ordering behavior are preserved.

## What happened

The [composed writeback record](../history/runtime-before-end-state/composed-writeback.md), [native object record](../history/runtime-before-end-state/composed-native-objects.md) and [argument write contract](../history/toolchain-before-end-state/ARGUMENT-WRITES-6531.md) preserve the October native-route experiments. The [2026-10-06 removal inventory](../history/2026-10-06-transitional-removal.md) explicitly removes per-call copy-in with staged writeback. This is historical design evidence, not a claim that every staged call produced an observed mismatch.

## Root cause

Inference: staging traded pointer-verifier difficulty for an implicit transactional memory model. Linux callers can observe aliases and intermediate effects; committing a copied record later changes that relationship.

## Options and trade-offs

Staging makes bounded buffers easier for stock verification, with low initial prototype effort but per-call copying and difficult shared-state fidelity. Broad runtime validation adds checks without recovering arbitrary alias behavior. In-place typed access avoids copies and matches source addresses, but requires sound bounds, lifetime, field authority and synchronization. The latter fits design P4/P6; its stock contract remains a real compilation problem.

## Decision and rule location

[Design Data stays where it is and Not part of the design](../../docs/design.md) require one typed memory and exclude per-call staged writeback.

## Notice it early

Ask whether two source pointers can alias, whether a call partially updates before faulting, and whether another CPU sees intermediate stores. A private sequential buffer test cannot answer those shared-object questions.

## Related lessons

[typed memory model](typed-memory-model.md), [native fallback](native-fallback.md), [fault semantics](fault-semantics.md).

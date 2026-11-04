# A finite model was not a compiled switching proof

A bounded event model or symbolic lemma check can reveal protocol defects, but cannot prove an actual compiled Linux discovery, migration and switching implementation.

## What happened

The 2026-10-07 [M2 closure history](../history/m2-closure-measurement-rounds.md) records an event diagnostic with 1,061 states/3,050 transitions and a conditional preservation argument with Z3 5.1.0: sixteen UNSAT queries and ten SAT missing-premise controls. Raw `results/m2-switching-preservation-20261007.tar.gz`; complete subsystem/KVM switches stayed zero. [Current switching obligations](../history/idioms/component-switching.md) freezes the expanded model until core admission and lists missing compiled runtime, weak-memory and liveness premises.

The 2026-08-20 [cold-restore model result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-cold-restore-formal-result.md) checked two writes, one call and three epochs (2,796 distinct states), explicitly excluding fairness, cryptographic correspondence, C refinement and crash durability. The 08-21 [private-conversion model](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-private-conversion-model-result.md) checked 119,716 states and 24 premise-removal mutants but likewise established no real adapter or KVM execution. These are useful bounded counterexample searches, not proofs of compiled Linux replacement.

The 2026-08-21 [hot-publication result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-hot-publication-result.md) additionally distinguishes syscall completion from no-pause service: both clean runs had drained=0 and roughly 0.814–0.832-second gate closures. Its 227,232-state model and successful harness workers do not exercise nonzero in-flight draining or prove latency bounds. The printed mixed_roles=0 was a verdict summary, not an independent epoch-tagged call trace. Raw `results/split-hot-publish-final-20260821a/`.

The [whole cold-restore report](https://github.com/eunomia-bpf/ebpfos/blob/7c02a678848fad2bebef422d64d642cd6bb387fd/docs/tmp/provider-split-20260818/split-cold-restore-formal-result.md) reports 5,983 generated states and 2,796 distinct states with an empty queue for its canonical two-write, one-call, three-epoch check. Its checkpoint and rejected-restore witnesses instead stop with 376 and 146 states still queued: the [whole model-check script](https://github.com/eunomia-bpf/ebpfos/blob/72b33c292e41044d3e930a3741266d366e94e412/formal/check-provider-split.sh) deliberately searches for violations of false witness invariants to demonstrate reachability. Those are not incomplete canonical safety passes or exhaustive searches of the witness configurations. No KVM change or checkpoint ABI was added; the report's latest runtime evidence is the earlier lineage-retirement run. The planned same-boot component restart is not machine-reboot durability or cross-boot rollback protection.

The [complete August 20 model](https://github.com/eunomia-bpf/ebpfos/blob/72b33c292e41044d3e930a3741266d366e94e412/formal/ProviderSplit.tla) also exposes the correspondence limits. `RejectInvalidRestore` sets a Boolean and changes no payload; `restoreValidated` is selected by the model's mutation mode rather than a hash/signature implementation. `SealCheckpoint` requires an empty finite role-token set and closes admission in that single action. `Spec` permits stuttering and adds no fairness. Inference: a seal reachability witness does not show that actual concurrent callers eventually drain, or that an actual malformed checkpoint parser rejects input. The model and report explicitly withhold those claims. A separate [write-return comparison](model-write-return-versus-guest-acknowledgement.md) now records the observed difference between model state labels and the guest's acknowledged write.

## Root cause

Inference: a mathematically useful result could be promoted beyond its stated premises, especially when no complete source closure supplied the modeled actions.

## Options and trade-offs

Abstract validation booleans and finite call tokens make missing-premise controls tractable and useful for protocol safety. Modeling actual validation, invocation/return events, gate closure before waiting and source memory ordering requires more state and a correspondence argument; executing the compiled protocol separately is still necessary. Keeping the current narrow model claim avoids that cost without claiming restart service or latency. The old witness counts are model-search work, not guest performance, and cryptographic gates from the retired signed route are not required by today's architecture. [complete August 20 model](https://github.com/eunomia-bpf/ebpfos/blob/72b33c292e41044d3e930a3741266d366e94e412/formal/ProviderSplit.tla), [whole cold-restore report](https://github.com/eunomia-bpf/ebpfos/blob/7c02a678848fad2bebef422d64d642cd6bb387fd/docs/tmp/provider-split-20260818/split-cold-restore-formal-result.md), [current design](../../docs/design.md).

Finite models are low-cost ways to find counterexamples but cover only their state space. Conditional induction extends the argument under assumptions, not the actual C++ emitter or kernel implementation. A full refinement/model plus real compiled concurrent KVM tests costs substantial effort and fits P5; it should follow core/subsystem compilation. Neither model proves stock admission, Linux equivalence or runtime performance.

## Decision and rule location

[Implementation Current phase](../history/2026-10-25-implementation-before-organization.md) defers model expansion; [AGENTS.md](../../AGENTS.md) forbids turning bounded checks into proof claims. [Design What is proven](../../docs/design.md) states the intended proof categories.

## Notice it early

Write premises and established scope beside every solver/model result. Count source admissions and real switches independently. Separate exhaustive safety checks from deliberately stopped reachability witnesses, and identify whether validators and acquired calls are actual source operations or abstract flags/tokens. [whole model-check script](https://github.com/eunomia-bpf/ebpfos/blob/72b33c292e41044d3e930a3741266d366e94e412/formal/check-provider-split.sh).

## Related lessons

[whole image course correction](whole-image-course-correction.md), [switching rollback state](switching-rollback-state.md), [effect ledger retirement](effect-ledger-retirement.md).

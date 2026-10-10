# A finite model was not a compiled switching proof

A bounded event model or symbolic lemma check can reveal protocol defects, but cannot prove an actual compiled Linux discovery, migration and switching implementation.

## What happened

The 2026-10-07 [M2 closure history](../history/m2-closure-measurement-rounds.md) records an event diagnostic with 1,061 states/3,050 transitions and a conditional preservation argument with Z3 5.1.0: sixteen UNSAT queries and ten SAT missing-premise controls. Raw `results/m2-switching-preservation-20261007.tar.gz`; complete subsystem/KVM switches stayed zero. [Current switching obligations](../idioms/component-switching.md) freezes the expanded model until core admission and lists missing compiled runtime, weak-memory and liveness premises.

## Root cause

Inference: a mathematically useful result could be promoted beyond its stated premises, especially when no complete source closure supplied the modeled actions.

## Options and trade-offs

Finite models are low-cost ways to find counterexamples but cover only their state space. Conditional induction extends the argument under assumptions, not the actual C++ emitter or kernel implementation. A full refinement/model plus real compiled concurrent KVM tests costs substantial effort and fits P5; it should follow core/subsystem compilation. Neither model proves stock admission, Linux equivalence or runtime performance.

## Decision and rule location

[Implementation Current phase](../implementation.md) defers model expansion; [AGENTS.md](../../AGENTS.md) forbids turning bounded checks into proof claims. [Design What is proven](../design.md) states the intended proof categories.

## Notice it early

Write premises and established scope beside every solver/model result. Count source admissions and real switches independently.

## Related lessons

[whole image course correction](whole-image-course-correction.md), [switching rollback state](switching-rollback-state.md), [effect ledger retirement](effect-ledger-retirement.md).

# One action vocabulary did not guarantee lookup/readdir agreement

A kernel can offer the same policy actions at lookup and directory iteration while a policy applies inconsistent rules at those two sites. The common interface alone does not guarantee a coherent visible namespace.

## What happened

The July 30 [mechanism-story review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-paper-mechanism-story-revision.md) rejected text assigning lookup/readdir coherence to the kernel. The revision stated that policies own this agreement and workload oracles test it. It retained the existing-object boundary and distinguished selected-directory iteration from unsupported synthetic aliases. This was a source-grounded design/paper correction using existing KVM evidence, not a new coherence proof or experiment.

## Root cause

The claim promoted availability of one decision vocabulary into an invariant between two independently executed policy decisions. That invariant still depends on policy state and rules.

## Options and trade-offs

Test both lookup and enumeration under each acknowledged state, at oracle/instrumentation effort. Restrict policy construction to a shared rule representation when it can preserve source behavior, with compiler work; even then concurrent updates need a defined visibility contract. Forcing kernel-side policy coordination expands ownership beyond the narrow hook. Today unmodified Linux compilation must preserve its actual namespace semantics; stock memory safety alone proves no cross-operation coherence, and no speed follows from a shared vocabulary.

## Decision and rule location

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) and [design Verification](../../docs/design.md) own unchanged stock admission and bounded evidence. The historical text assigned coherence to policy and bounded workload checks. Current [design P4/P5 and components](../../docs/design.md) owns full state/effect fidelity.

## Notice it early

Hide or select a name and compare lookup, open and enumeration before and after updates. Do not infer namespace membership from an aggregate hook counter.

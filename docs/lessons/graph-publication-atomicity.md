# Separate route updates exposed a mixed provider graph

Local compatibility of two replacements does not preserve a coupled Linux object if a caller can observe one new role and one old role during publication.

## What happened

The 2026-08-18 [historical plan-review](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/plan-review.md) rejected two independent route switches because a crash or racing call could observe mixed reader/writer versions. [historical runtime-graph-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/runtime-graph-result.md) records combined-only runtime support at `16e15341`; [historical independent-dispatch-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-result.md) later records separate executing providers at `c6e13569`, raw `/home/will/workspace/ebpfos/results/split-dispatch-committed-20260818a`. The result covered the synchronized normal path, not arbitrary graph rewrites.

## Root cause

The proposed per-node transactions had no single graph linearization point. This is a design counterexample from the review, not a claimed observed application corruption.

## Options and trade-offs

Independent updates cost little but permit mixed state. Publishing one immutable role bundle and pinning it per call preserves version consistency, with drain/publication coordination cost. A shared map avoids copying but changes ownership and skips the tested split-state problem. Stock verifier acceptance of each provider is a separate obligation; no universal overhead benefit was established.

## Decision and rule location

[Design P4/P5 and replacement](../design.md) owns Linux state, typed exports and atomic replacement; [AGENTS.md](../../AGENTS.md) keeps runtime policy in compiled components and stock verification unchanged. These hand-written native/BPF experiments are retired; their bounded results are not a compiled switching proof.

## Notice it early

Race calls and failure between every proposed publication step. Ask which single bundle the call owns throughout nested role dispatch.

# Separate route updates exposed a mixed provider graph

Local compatibility of two replacements does not preserve a coupled Linux object if a caller can observe one new role and one old role during publication.

## What happened

The 2026-08-18 [historical plan-review](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/plan-review.md) rejected two independent route switches because a crash or racing call could observe mixed reader/writer versions. [historical runtime-graph-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/runtime-graph-result.md) records combined-only runtime support at `16e15341`; [historical independent-dispatch-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-result.md) later records separate executing providers at `c6e13569`, raw `/home/will/workspace/ebpfos/results/split-dispatch-committed-20260818a`. The result covered the synchronized normal path, not arbitrary graph rewrites.

The September 21 [6681687c loader patch](https://github.com/eunomia-bpf/ebpfos/commit/6681687c78fe2e05b77e1c0f07a398a4fa435257) separated preparation from publication: every member loaded from one ELF snapshot, and failure closed all FDs acquired by that attempt while retaining the original error. Its injected host loader used `/dev/null` FDs and failed the third member; the fixture asserted that the first two closed and the unacquired third stayed open. This is a committed resource-cleanup control, not an actual stock load or runtime publication result. Complete preparation still left state/interface/migration obligations before visibility; this old native loader is not the current compiled runtime.

On September 23 [e5a6beb6](https://github.com/eunomia-bpf/ebpfos/commit/e5a6beb64287d409ff8300e87f2c4fb6fbb07151) found the corresponding file-set boundary incomplete. The old build published a staged role envelope, then wrote the runtime's member and continuation-edge files separately in the Make recipe. The repair wrote all three in the staging directory before its rename and derived each destination digest from the already bound member. Its committed host fixture compared the actual member list and edge destination. Inference from the source order: interruption between those former writes could expose an incomplete or inconsistent runtime package. No interrupted-run witness, new KVM result or power-loss durability proof is claimed; atomic host-directory visibility is also separate from an atomic running-kernel epoch switch.

## Root cause

The proposed per-node transactions had no single graph linearization point. This is a design counterexample from the review, not a claimed observed application corruption.

## Options and trade-offs

Independent updates cost little but permit mixed state. Publishing one immutable role bundle and pinning it per call preserves version consistency, with drain/publication coordination cost. A shared map avoids copying but changes ownership and skips the tested split-state problem. Stock verifier acceptance of each provider is a separate obligation; no universal overhead benefit was established.

For preparation and build output, one complete candidate set permits abort before visibility and cleanup of only candidate-owned resources. Publishing an envelope early is simpler but leaves later consumers without its actual members/edges; rebuilding those files afterward can mix artifacts. Staging small coupled metadata and closing acquired FDs costs modest host work, while copying canonical IR/BTF/images is unnecessary and forbidden on this shared disk. The [September loader](https://github.com/eunomia-bpf/ebpfos/commit/6681687c78fe2e05b77e1c0f07a398a4fa435257) and [file-set repair](https://github.com/eunomia-bpf/ebpfos/commit/e5a6beb64287d409ff8300e87f2c4fb6fbb07151) supply preparation facts only, with no measured runtime speedup. Today [Design Safety/loading](../design.md) requires the compiled runtime to establish the complete candidate and publish its actual dependencies together.

## Decision and rule location

[Design P4/P5 and replacement](../design.md) owns Linux state, typed exports and atomic replacement; [AGENTS.md](../../AGENTS.md) keeps runtime policy in compiled components and stock verification unchanged. These hand-written native/BPF experiments are retired; their bounded results are not a compiled switching proof.

## Notice it early

Race calls and failure between every proposed publication step. Ask which single bundle the call owns throughout nested role dispatch.

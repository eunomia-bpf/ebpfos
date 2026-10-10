# Inlining erased API names from callee-effect classification

An optimized callee can contain a Linux API’s operations after its named call has disappeared. Effect classification based only on the callee name and immediate calls misses that retained source meaning.

## What happened

On 2026-10-06, 18bde08e extended native-callee classification with inlined debug API scopes within that callee’s own body. Native RCU candidates rose from 61 to 305, references from 66 to 180, list/tree from 20 to 210 and interrupt-state from zero to 181. Only native-effect labels changed in 518 root sets; own-body labels and historical KVM outcomes stayed unchanged. Thirty-eight fixtures included non-transitive propagation controls. The late ea693a21 closure census subsequently excluded native-effect descriptions from lowering bundles and followed the real callee bodies. Raw: `results/m2-idiom-native-scopes-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Root cause

Root-body detection already inspected inlined scopes, while callee classification used a narrower source representation. Inference: inconsistent handling of optimization made the same source idiom visible in one report and absent in another. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Options and trade-offs

Names alone are cheap but lose inlined operations. Retained debug scopes recover candidate API meaning with modest analysis, but missing scopes remain unknown and presence does not establish execution or balanced lock/RCU regions. Recursively merging arbitrary callee summaries can overclaim coverage; the old classifier intentionally stopped at the immediate body. Today’s full compiled closure must follow all actual callees and their stock-checkable contracts. Report labels alone change neither Linux semantics nor performance. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Decision and rule location

The historical detector included local inlined API scopes. [The final closure census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md) and [today’s design](../design.md) require compiled implementations and exclude native-effect labels as independent replacements. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Notice it early

Compare named-call and inlined forms of one API. Retain actual instruction/source sites and a negative transitive case; separate source scope presence from a paired region and from complete callee admission. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

# Inlining erased API names from callee-effect classification

An optimized callee can contain a Linux API’s operations after its named call has disappeared. Effect classification based only on the callee name and immediate calls misses that retained source meaning.

## What happened

On 2026-10-06, 18bde08e extended native-callee classification with inlined debug API scopes within that callee’s own body. Native RCU candidates rose from 61 to 305, references from 66 to 180, list/tree from 20 to 210 and interrupt-state from zero to 181. Only native-effect labels changed in 518 root sets; own-body labels and historical KVM outcomes stayed unchanged. Thirty-eight fixtures included non-transitive propagation controls. The late ea693a21 closure census subsequently excluded native-effect descriptions from lowering bundles and followed the real callee bodies. Raw: `results/m2-idiom-native-scopes-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

The whole earlier/later tables make the scope of that movement explicit. Among the 982 listed rejected roots, 512 observed sets changed between the reference-family and inlined-scope versions; only native-effect labels changed, while own-body labels and first-stage rows stayed the same. The [dated inlined-effect record](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census) reports 518 changed roots over the whole census, a wider scope than this rejected-only table. The agreement table stayed 339 agreeing, 28 disagreeing and 438 unclassified. The greedy ranking changed because its descriptive requirements changed, without another stock load. Raw: results/m2-idiom-reference-families-20261006.tar.gz and results/m2-idiom-native-scopes-20261006.tar.gz. [whole reference-family revision at 954a6f43](https://github.com/eunomia-bpf/ebpfos/blob/954a6f43be41bbc8db8a415c47b55fe422fcc514/experiments/m2-busybox-set/IDIOMS.md), [whole inlined-scope revision at 18bde08e](https://github.com/eunomia-bpf/ebpfos/blob/18bde08e0eca649c982b40e8a96a7aaa2601f13b/experiments/m2-busybox-set/IDIOMS.md). This comparison is a read of the complete committed tables, not a rerun or a causal verifier finding.

## Root cause

Root-body detection already inspected inlined scopes, while callee classification used a narrower source representation. Inference: inconsistent handling of optimization made the same source idiom visible in one report and absent in another. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

A detector can change native-import labels in many roots without changing what their own source bodies do or what the previously loaded objects passed. Inference: confusing the whole-census and rejected-table scopes could turn different denominators into a false program delta. [whole reference-family revision at 954a6f43](https://github.com/eunomia-bpf/ebpfos/blob/954a6f43be41bbc8db8a415c47b55fe422fcc514/experiments/m2-busybox-set/IDIOMS.md), [whole inlined-scope revision at 18bde08e](https://github.com/eunomia-bpf/ebpfos/blob/18bde08e0eca649c982b40e8a96a7aaa2601f13b/experiments/m2-busybox-set/IDIOMS.md).

## Options and trade-offs

Names alone are cheap but lose inlined operations. Retained debug scopes recover candidate API meaning with modest analysis, but missing scopes remain unknown and presence does not establish execution or balanced lock/RCU regions. Recursively merging arbitrary callee summaries can overclaim coverage; the old classifier intentionally stopped at the immediate body. Today’s full compiled closure must follow all actual callees and their stock-checkable contracts. Report labels alone change neither Linux semantics nor performance. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

Keeping separate own-body and immediate-callee labels makes optimization-related omissions visible with small report effort. Merging those labels into a universal effect implementation is easier to count but leaves the actual Linux callee code uncompiled. Full source closure costs compiler and linking work and must meet the unchanged stock checks; neither 512 changed rows nor the reordered bundles establishes runtime performance. [whole reference-family revision at 954a6f43](https://github.com/eunomia-bpf/ebpfos/blob/954a6f43be41bbc8db8a415c47b55fe422fcc514/experiments/m2-busybox-set/IDIOMS.md), [whole inlined-scope revision at 18bde08e](https://github.com/eunomia-bpf/ebpfos/blob/18bde08e0eca649c982b40e8a96a7aaa2601f13b/experiments/m2-busybox-set/IDIOMS.md), [Design Compilation](../../docs/design.md).

## Decision and rule location

The historical detector included local inlined API scopes. [The final closure census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md) and [today’s design](../../docs/design.md) require compiled implementations and exclude native-effect labels as independent replacements. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

The intermediate report retained source-scope labels as measurement, and the final census replaced native-effect bundles with real callee-body obligations. [Design Compilation and Measurement](../../docs/design.md) owns that complete graph; a broader descriptive count is no additional product authority. [whole inlined-scope revision at 18bde08e](https://github.com/eunomia-bpf/ebpfos/blob/18bde08e0eca649c982b40e8a96a7aaa2601f13b/experiments/m2-busybox-set/IDIOMS.md), [final census](https://github.com/eunomia-bpf/ebpfos/blob/ea693a213fa0c19a4c1c7db1033622471f062ac4/experiments/m2-busybox-set/IDIOMS.md).

## Notice it early

The [void static-call NULL controls/CSV](../archive/experiments/sc-static-calls/STATIC-NULL-STATES-20261012.md)
initially expected four bindings, but the unused `__SCT__nonnull_void` C
declaration had no LLVM declaration. Three emitted rows caused the control
to stop. Adding its actual caller retains the declaration and checks the
non-nullable case. The failed control and final source are kept in
`results/sc-static-null-20261011.tar.gz`; this repair adds no kernel producer
or admission. Inspect emitted declarations before assuming C declarations
form a compiler test's inventory.

The [APIC registration comparison/CSV](../archive/experiments/sc-static-calls/APIC-REGISTRATIONS-20261011.md)
first requests `disable_apic` by its C spelling. Neither frozen query finds
that inlined routine as an IR body, so both stop before producing results.
The saved graph identifies its actual installer caller `init_apic_mappings`;
the corrected eleven-body queries complete. Failed opens and final outputs
remain in `results/sc-apic-registrations-20261011.tar.gz`. Select actual IR
definitions before interpreting source-level routine names as compiler units.

Compare named-call and inlined forms of one API. Retain actual instruction/source sites and a negative transitive case; separate source scope presence from a paired region and from complete callee admission. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

Compare named rows and own-body labels as well as aggregate counts. State whether a change covers all census functions, listed rejected roots, load-only failures or the classified subset before interpreting it as an improvement. [whole reference-family revision at 954a6f43](https://github.com/eunomia-bpf/ebpfos/blob/954a6f43be41bbc8db8a415c47b55fe422fcc514/experiments/m2-busybox-set/IDIOMS.md), [whole inlined-scope revision at 18bde08e](https://github.com/eunomia-bpf/ebpfos/blob/18bde08e0eca649c982b40e8a96a7aaa2601f13b/experiments/m2-busybox-set/IDIOMS.md).

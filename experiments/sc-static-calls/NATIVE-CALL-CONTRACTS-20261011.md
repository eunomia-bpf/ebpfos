# Complete native call contracts

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Compare duplicate complete nominal BTF record graphs in callback prototypes; retain every field, qualifier and annotation | Pending WK; three false prototype refusals removed at `get_parent` sites; scoped product lowering replaces five indirect calls in three firmware callers | Four canonical source bodies LLVM-verified; existing static/indirect suites and recursive graph controls pass; no KVM |

`fwnode_operations.get_parent` blocks 1,490 CORE / 14,367 image roots in
M2's saved graph (overlapping). Native `fwnode_handle` IDs 41803/41804 and
callback prototypes 968/8240 describe equal complete graphs. The comparison
now shares the existing storage-graph checker; equal names or sizes alone
remain insufficient. Repeated return/argument pointer pairs are checked on
separate paths; changed fields, names, anonymous roots, qualifiers and declaration tags refuse.

The four-body query changes no discovery IR or target membership. Its
three prototype failures had also supplied opaque write effects: the scoped
lowering changes seven indirect calls to two. Those two property calls retain
the dispatch argument-limit barrier. Other whole-image unknown writes and key
updates still keep APIC/clock open; scoped closure is not whole-image closure.
WK `115921` has a compiler-only checkpoint of 17,248 originals, with admission
and closure pending. No SC-owned loss appears in completed `111520`.

The later [source-completeness repair](SOURCE-EFFECT-COMPLETENESS-20261011.md)
refuses those partial-reader dispatches: unread definitions leave their writer
effects unknown. The prototype comparison remains valid; those lowering
counts establish neither a complete source target set nor admission.

[Key data](native-call-contracts-20261011.csv). Raw
`results/sc-native-call-contracts-20261011/`, compressed after publication to
`results/sc-native-call-contracts-20261011.tar.gz`, retains frozen baseline and
candidate sources, four-body discovery/lowering pairs, controls and identities.
Canonical IR/BTF stay in place. Initial builds lacked the pinned libbpf version
header; the repaired snapshots include its headers. No full batch, closure
fixture, BPF load or source execution was run.

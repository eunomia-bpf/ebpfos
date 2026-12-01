# Opaque pointers hid incompatible source layouts

LLVM opaque pointers can hide a caller/callee disagreement about the layout of the object they share, even when both callable ABIs appear identical.

## What happened

An earlier instance occurred on 2026-09-21 in the old pointer pass's interprocedural argument analysis. [e587ad8d](https://github.com/eunomia-bpf/ebpfos/commit/e587ad8d97e3c2864132778c8bf6b9ba4f6577a7) added propagation of the callee's object type as well as its span, and refused equal nonzero spans with incompatible known type descriptions. The committed LLVM fixture forwards the same pointer from an entry writing an i64 field of `%other` to a leaf writing an i32 field of `%object`; both records occupy 32 bytes, but their fields differ. The fixture requires refusing the entry's relation while retaining the leaf's own relation. This establishes an inspected compiler rule and a host control, with no passing fixture run or KVM admission claimed by this patch. [Whole argument fixture](https://github.com/eunomia-bpf/ebpfos/blob/e587ad8d97e3c2864132778c8bf6b9ba4f6577a7/tests/llvm-guarded-pointer-integer/test_arena_pointer_arguments.py).

The 2026-10-05 [LK STATUS archive](../history/toolchain-before-end-state/lk-native-routes/STATUS.md), stale source-pointee layout section, records the old linker accepting a caller storing `{100, 7}` and a callee reading the reversed layout: linked host result 100 versus source result 7. Same-size recursive records and array dimensions reproduced the defect. The repaired comparison refused stale layouts while matching layouts/aliases passed twenty-four host cases. This is observed host miscompilation, not KVM execution.

The same type-identity mistake appeared in the 2026-10-05 [source-record analysis](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-SOURCE-RECORDS.md): matching names and storage sizes assigned native descriptions to different same-size fields and rejected valid duplicates. The first record-only repair still let typedefs bypass comparison. Eight final structural controls required a unique full graph for records and aliases. Descriptions changed in 23 modules and declined overall; all loaded sections and terminal decisions remained the same across 100 objects, zero admissions. Raw: `results/v-btf-source-records-20261005.tar.gz`. This is a repair of descriptive analysis, not new pointer authority. Early controls must include both direct and typedef-wrapped same-size reordered layouts.

## Root cause

The September propagation merged span/proved/writable facts without retaining the object type they described. The later opaque LLVM pointer types omitted source pointee structure from ordinary ABI checks. The source report identifies the missing layout comparison.

## Options and trade-offs

Comparing scalar call types is cheap but insufficient. Comparing only total size misses reordered fields. Recursive source/BTF layout comparison costs analysis effort and catches the observed bug without inventing runtime provenance. Joint type-version publication adds migration/quiescence effort but preserves Linux field meaning. It fits P4/P5; comparisons have build/load cost, while direct calls retain performance.

Propagating actual type descriptions prevents this equal-extent conflation at modest compiler effort; blanket refusal of every forwarded pointer would lose valid calls. The old comparison was still a descriptive arena analysis, and its unequal-span selection of the larger type was not a general layout compatibility proof. Today's C++ source/BTF analysis needs the complete real layout and object facts; a matching size or a sidecar type string cannot create stock pointer authority. No timing or admission gain was measured by the September patch, and the arena route remains retired. [Historical propagation rule](https://github.com/eunomia-bpf/ebpfos/commit/e587ad8d97e3c2864132778c8bf6b9ba4f6577a7), [current typed memory design](../../docs/design.md).

## Decision and rule location

[Design type versions and one live shared layout](../../docs/design.md) owns compatibility. [CONTRIBUTING.md](../../CONTRIBUTING.md) permits checks that catch observed bugs, including this mismatch.

## Notice it early

Test equal-size field reorder, nested pointer records and changed array dimensions. Include a caller forwarding the same pointer after using a different equal-sized record view; inspect the propagated type as well as the maximum span. Keep typedef/file-name differences separate from true layout meaning.

## Related lessons

[function type safety units](function-type-safety-units.md), [debug type recovery](debug-type-recovery.md), [measurement identity drift](measurement-identity-drift.md).

## First embedded-member contracts, 2026-10-14

The [native forwarding comparison/CSV](../../experiments/v-verifier/NATIVE-FORWARDING-REGRESSIONS-20261014.md) finds that an unchanged formal can name an enclosing source object while a native consumer expects its first embedded struct at offset zero. Preserve the complete matching enclosing parameter type, rather than replacing it with the consumer's smaller record. Conditional consumption also needs the source's existing non-null obligation; a flag alone proves none. Thirty-two controls check nested embeddings, displaced/union members, nullable branches and unchanged executable operands. The 85-root KVM comparison changes 23 objects but admits zero roots: fifteen failures move to caller checks, and all authority tables remain identical. A valid current-task producer admits the representative and matches 4,096 separate-native records; buffer, NULL and scalar inputs do not acquire a capability from the description. Raw: `results/v-native-forwarding-regressions-20261014/`.

The October18 [P native writer-view comparison/CSVs](../experiments/p-asm-files/entry-writer-20261018/analysis.md) restores generated byte-buffer descriptions only after complete saved-source/native record agreement. All18 installed instruction sections match;the field analyzer newly describes three unchanged tty stores at actual ktermios fields. Five former ABI refusals reach real bounds failures:rb_node24 at+32/+56,bpf_map320 at+320,inode504 at+520. A matching root prototype supplies no enclosing allocation extent;the shared RT runs retain4 links and add0. No source span is promoted to native memory authority.

The [October19 used-field entry comparison/CSVs](../experiments/v-verifier/ENTRY-FIELD-LAYOUT-20261019/analysis.md) finds a real added `bpf_subprog_info.requires_rcu` bit at254 in source but not native BTF, despite equal outer sizes. The image also retains two incompatible `bpf_verifier_env` records (264008/182008 bytes); nominal input typing must still refuse that ambiguity. Match every actually accessed field by name,offset,width and complete leaf type,retaining const layers and following each defined consumer at each distinct offset. Keep an already lowered address word integer through normal packet restoration;do not manufacture a typed pointer. Changed used fields,bulk accesses,pointer escapes and recursive consumers refuse. The whole25-name group preserves18 body ELFs/four complete admissions and newly links two core entries;448 compiled calls accompany416 native-matching BPF-load decisions per window. Raw:`results/v-entry-layout-proof-20261019/`.

The [October21 runtime initializer batch/CSV](../experiments/rt-live/literal-state-batches-20261021/analysis.md) retains `rt_mutex_proxy_unlock` at `image-link: unmatched source storage type 262`: admission of its retained compiler unit on another image does not establish the live storage contract on this L1. The scoped batch publishes three independently compatible initializers instead, with zero observed calls to those entries and no credit for the refused function. Both native/compiled KVM boots pass their surrounding mount/file regression; this is no repair of the incompatible type. Raw: `results/rt-literal-state-batches-20261021-01/`.

The [October 26 inode binding step/CSVs](../archive/experiments/rt-linking/inodes-20261026/analysis.md)
retains a different opaque-type boundary: the complete original
`fs/anon_inodes.c` intentionally has only a forward declaration of
`mnt_idmap`. The ordinary complete-effects mode refuses the unchanged
`anon_inode_setattr` prototype before publication. The existing differential
mode compares the two actual source bodies and reports zero changed or
dependent effects; neither body accesses the opaque object. No type
completion, pointer authority or checker weakening is introduced. Native
BTF/ABI checks still apply. This supports that unchanged-body comparison,
not a future change that reads or writes the opaque type. The initial KVM
refusal remains retained alongside successful inode and RCU runs.

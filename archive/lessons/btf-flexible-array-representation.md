# LLVM and BTF described the same flexible array differently

A zero-storage flexible array can have LLVM debug subrange count -1 and BTF element count zero. Comparing those encodings literally rejects a matching source graph; normalizing them must not invent bounds for the allocated tail.

## What happened

The 2026-10-05 d7925cea incomplete-graph trial found this mismatch alongside nested forward declarations and omitted pointer tags. Normalizing only zero-storage count -1 arrays expanded emitted contracts from 45 in 34 objects to 104 in 81. The broad candidate still admitted seven of 150, with no executable-section changes or gain, and was reverted. The subsequent parameter-identity record tolerated the missing description without importing a replacement whole graph; its complete 784-object KVM load gained is_mergeable_anon_vma, six→seven admissions. That combined change does not isolate an array-normalization gain. Raw: results/v-btf-incomplete-20261005.tar.gz and results/v-btf-parameter-20261005.tar.xz. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Root cause

The incomplete-graph report identifies equivalent zero-storage encodings rejected by complete-graph matching. Inference: representation equality was substituted for C type agreement. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Options and trade-offs

Keeping every encoding literal is conservative but excludes a valid description. Normalizing the one evidenced zero-storage form preserves type meaning; accepting arbitrary negative or dynamic counts would lose real uncertainty. Replacing a whole native graph can encounter unrelated tags and ambiguity; retaining available matching source facts avoids that import effort. Neither description proves allocation extent, pointer provenance or write authority. The distinction fits today's source types and separate bounds proof; no performance gain was measured. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Decision and rule location

The whole-graph candidate was reverted; the later parameter matcher preserved source graphs and tolerated the named missing-description forms. [Design memory and Types and layouts](../../docs/design.md) and [array-member bounds](array-member-bounds-versus-allocation.md) keep actual allocation bounds separate. General flexible-tail proof remains **open**. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Notice it early

Compare storage size as well as subrange encoding. Test the zero-storage form alongside dynamic bounds, other negative counts, conflicting tags and accesses beyond the allocated tail. [Incomplete graphs](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [parameter-identity follow-up](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-PARAMETER-GRAPHS.md).

## Nonempty array dimensions, 2026-10-14

The W4 source transaction hit this representation difference again while
binding `inat_group_tables`: LLVM retained nested dimensions and native
DWARF/BTF flattened them. Native variable binding now compares the checked
product of nonzero dimensions, the exact positive byte extent and the
existing leaf-type compatibility rule. Pointer width and pointer target
mismatches still refuse. The component import preflight uses the same
compatibility fallbacks as the actual loader, so a stricter preliminary
comparison cannot discard these valid objects. General CO-RE field matching is unchanged. The
KVM load passes that import and next refuses trusted source recursion before
publication; this is no claim that the linked workloads executed.
Raw: `results/wk-w4-array-paths/linked`.

The [October 24 entry repair/CSV](../experiments/p-asm-files/native-array-entry-20261024/analysis.md)
finds the same representation difference in emitted entry BTF: xa_node.tags
is flattened as three elements natively and emitted as 3×1 by LLVM. Matching
the source layout was insufficient; the physical description must use the
native array shape too. The compiler now imports that shape only after both
complete source and physical layouts match, preserving source metadata and
argument tags. One cold entry gains, with unchanged instructions and no new
KVM admission or runtime link credit.

The [SC storage check/CSV](../archive/experiments/sc-static-calls/ARRAY-STORAGE-20261014.md)
finds canonical BTF type 2741 as 42 contiguous scalar elements, while LLVM
retains `7 × 3 × 2` in both PMU cache-array fields. Comparing each dimension
literally rejects the enclosing record. Normalizing only nonempty array
layers with checked products, unchanged leaf storage and exact total extent
removes 80 false unresolved stores from the selected writer in both canonical
and WK prepared bodies. Thirteen storage controls retain wrong extent, scalar/
pointer, callback-slot and zero-bound refusals; 106 import groups pass.
The unused bit-walk candidate has no additional effect and is withdrawn.
Raw: `results/sc-array-storage-20261014/evidence.tar.gz`. This is source-effect
attribution with identical IR, not allocation authority, a closed target set
or admission; remaining unknown writes and WK measurements stay open.

The [October 16 native unsized-storage comparison/CSVs](../archive/experiments/u-imports/unsized-native-storage-20261016/analysis.md) matches absent/zero DWARF subrange counts to BTF zero-bound element types, then separately proves the actual unique ELF extent with the existing complete scalar-tail rule. It preserves the nominal C record size, alias/phase/contract refusals and encoded-location exact-size checks. Nine PoC objects bind; incomplete elements and conflicting layouts refuse. The 827-body scheduler cut and complete 113-root BusyBox group retain their outcomes. The actual init_mm comparison advances to the compiler matcher depth limit at 65, while its allocation proof remains open; neither a type-comparison advance nor an added prototype-capture description is a Linux function admission.

The [October 16 complete native-type worklist/CSVs](../archive/experiments/u-imports/graph-native-storage-20261016/analysis.md) replaces recursive depth rejection with a finite comparison of every reachable DWARF/BTF pair. A root succeeds only after all local obligations pass. The old cutoff also hid a compatible alternative native identity and falsely accepted a shallow synthetic object; complete nominal comparison now refuses it. Seven deep PoC bindings gain, with zero Linux binding losses in the 827-body scheduler and complete 113-root storage group. init_mm reaches an explicit source declaration versus native FWD pair; no complete pointee layout or function admission is inferred.

The [October 16 opaque stored-target comparison/CSVs](../archive/experiments/u-imports/opaque-native-storage-20261016/analysis.md) compares explicit, fieldless and sizeless source declarations to unique native BTF FWD records behind pointers. It retains kind/name/qualifier/tag/contract checks and refuses mixed complete/forward identities. Seven PoC objects bind with no invented field layout. Linux init_mm passes mem_cgroup and next stops at qualified void; native outputs and complete scheduler/113-root storage outcomes stay unchanged. A declaration identity is not a layout, allocation, lifetime or non-NULL proof.

The [October 16 qualified-void storage rule/CSVs](../archive/experiments/u-imports/void-native-storage-20261016/analysis.md) matches an absent DWARF child to native type 0 only behind a pointer, retaining each qualifier, typedef, tag and enclosing layout. Eight representative objects bind (seven new). This completes the real init_mm graph/allocation binding and 22 other native objects without resizing nominal types. Real storage removes the private init_mm initializer dependency on init_top_pgt: all seven WK storage regressions pass that stage. The full 113-root group advances 23 roots past 30 errors, adds six storage-stage completions and loses no binding; bodies and all writer facts remain equal through full type graphs. Verifier admission, runtime entry and cost remain unmeasured.

The [October 16 structured flexible-storage comparison/CSVs](../archive/experiments/u-imports/aggregate-native-storage-20261016/analysis.md) extends the separate allocation proof to complete fixed-stride records, unions, pointers and nested fixed arrays. It compares the actual physical element, preserves nominal C types, and refuses raw-byte substitutes, incomplete elements, aliases and unproved accesses. Seven representative allocations bind; init_struct_pid and bpf_empty_prog_array gain original native VARs with their real larger allocations. All 290 control rows pass. Scheduler827 gains one binding; the complete current92-root storage group advances12 past the missing-VAR class, removes11 errors and gains four storage completions, with zero losses. copy_process still refuses an unproved pointer PHI. Bodies and all writer facts retain meaning; layout/allocation proof supplies no pointer trust, non-NULL fact, write authority or verifier admission.

The [October 31 callback-view continuation](../experiments/v-linking/l9/zero-callbacks/analysis.md)
finds the same distinction in binding discovery: a GNU zero-length array can
describe callback cells backed by another member of its actual holder. The
shared Source walker retains its concrete indices only with an allocation
extent and a tail position, matching the existing Native field resolver. A
non-tail empty member cannot claim an adjacent callback. Focused units retain
the earlier omission and the corrected boundaries; real KVM exercises the
automatically discovered zero-length paths, verified binding and rollback.
This supplies no dynamic capacity, write authority or deferred origin.

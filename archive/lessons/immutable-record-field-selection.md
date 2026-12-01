# Mixed records did not require flattening every field

A table of immutable Linux records can contain a finite integer field alongside pointers, other integer widths and padding. Requiring the whole record to be homogeneous rejects a supported scalar read; flattening the whole record instead would invent values for padding or turn pointer representation into scalar authority.

## What happened

On 2026-10-10 [04ddaef7](https://github.com/eunomia-bpf/ebpfos/commit/04ddaef7) added exact scalar-field selection to the C++ table pass. Three reads in `intel_pt_validate_hw_cap` folded; its focused diagnostic grew from 46 to 153 BPF slots and independently admitted with 2,348 processed verifier instructions. The baseline rejected an unbounded offset. The [V analysis](../../experiments/v-verifier/WHOLE-IMAGE.md) records 4,096 matching separate native/BPF KVM pairs over varied capability words, all 18 descriptors and both returns. A second original-source comparison also matched 4,096 pairs, but its zero-initialized capability words optimized the native oracle to a constant return; that comparison alone did not exercise native `tzcnt`.

The [host control](../../tools/componentizer/idioms/test_constant_field_tables.py) retains 61 paired cases, five exclusions, a wrapped cross-field counterexample, unchanged native IR and repeated-pass stability. Pointer, partial-width, volatile, atomic and unsupported wide-index/24-byte-stride reads remain loads. Raw evidence is `results/v-constant-fields-20261010.tar.gz`, including `summary.json`, `host/`, `differential-{baseline,original,control}/` and `regression-*/`. Whole-image admission gain and runtime speed remain unmeasured by this control; this workstream did not rerun it.

The [October18 complete storage comparison](../archive/experiments/u-imports/constant-storage-20261018/analysis.md) finds a related early-binding case in fixed memory copies. Ordinary optimization had not yet materialized their immutable bytes when storage import required a real source allocation. Exact byte-range materialization removes41 source obligations across40 functions in the complete774-root class, advances1 to a missing native-callee binding, admits0 and loses0. All11 preceding complete-load admissions remain. Six copy shapes/twenty exclusions,12,288 host full-buffer cases and2,048 separate-native KVM histories pass. Mixed records may contain pointers elsewhere; their representation and padding are still excluded from the copied range. This supplies no field invariant or in-place replacement gain. The existing [constant-data idiom](../history/idioms/constant-tables.md) owns the rule; raw sources/commands/guests are under `results/u-constant-storage-20261018/`.

## Root cause

The dense-storage matcher answered whether every cell could be flattened, while this source operation needed only one precisely identified field. The repaired analysis follows the record member and actual row offsets, requiring each selected initializer to be an integer constant of exactly the loaded type. The [idiom design](../history/idioms/constant-tables.md) distinguishes this projection from homogeneous storage flattening and retains the modular-address proof.

## Options and trade-offs

Keeping the source load preserves Linux semantics but retains the observed verifier offset rejection. Flattening mixed bytes would reduce matcher effort at the cost of losing type and padding semantics. Selecting only the exact immutable scalar field preserves defined values without deriving pointer permissions; it adds analysis and can substantially enlarge BPF code, as the 46→153-slot control shows. The existing row/word limits bound expansion, and unsupported address arithmetic remains unchanged. A source-specific helper or altered record layout would change the input or runtime contract. The generic C++ selection fits [Design P2/P3/P4](../../docs/design.md), keeps stock rules unchanged and requires whole-image and performance measurement before claiming a gain.

## Decision and rule location

[The table idiom](../history/idioms/constant-tables.md), [field analysis](../../tools/componentizer/idioms/finite_global_loads.h) and [immutable-table pass](../../tools/componentizer/idioms/constant_table_loads.cpp) own exact field/type and offset requirements. [Design Measurement](../../docs/design.md) owns admission accounting. No new object-lifetime or pointer-authority rule follows from constant scalar values.

## Notice it early

Inspect the selected member and allocation address separately from neighboring fields. Include padding, pointer neighbors, partial-width loads and non-power-of-two stride wrap in negative controls. Compare varied source data and both results, then independently load the named global; a zero-data native oracle or removed source load alone cannot establish an image gain. These controls are retained in the cited host test and V archive.

## Related lessons

[Complete storage addresses](constant-storage-address-chains.md), [record-stride wrap](record-stride-wrap.md), [live mutable loads](mutable-table-loads-stay-live.md), [scalar diagnostic coverage](narrow-scalar-differential-driver.md), [current baseline before a candidate](current-baseline-before-candidate.md).

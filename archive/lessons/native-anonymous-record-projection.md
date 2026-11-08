# A native anonymous record projection lost its containing field

Clang can address a native anonymous record directly through its containing object. Requiring the GEP's physical record to equal the whole containing BTF layout loses real field dependencies; accepting any equal-layout record would instead invent identity and callback authority. The [SC analysis](../archive/experiments/sc-static-calls/native-anonymous-record.md) records this narrower problem separately from traversing unions.

## What happened

On 2026-10-10, [382f80ff](https://github.com/eunomia-bpf/ebpfos/commit/382f80ff552df03ae1b80ef5379ca07ad4fdb817) repaired the C++ field analysis for `folio_mark_dirty`. The saved priority table counts 1,486 CORE and 14,348 image roots reaching it. Following one complete matching native record at offset zero recovers three load types and `address_space_operations.dirty_folio`, with observed stored target `noop_dirty_folio`. The value flow still contains `memory_flow` and NULL: the target set remains open. Five clock rows are unchanged, zero immediate admissions are expected, and no KVM comparison was run. [Analysis and CSV](../archive/experiments/sc-static-calls/native-anonymous-record.md).

The product pass verification and existing C++ controls pass. New controls refuse shifted storage, two equal-layout alternatives and a changed first GEP stride. LLVM 18.1.3 reads canonical IR/BTF in place. Raw `results/sc-native-anonymous-record-20261010.tar.gz` retains paired flow rows, checks, source snapshots and the patch; neither `discover()` nor a whole-image batch was run. [Source/control patch](https://github.com/eunomia-bpf/ebpfos/commit/382f80ff552df03ae1b80ef5379ca07ad4fdb817), [key CSV](../archive/experiments/sc-static-calls/native-anonymous-record-20261010.csv).

## Root cause

The analysis demanded whole-object physical-layout equality before resolving the GEP member. The actual object's struct/union graph contained the physical record as a native zero-offset projection. Recovering that graph restores a source field; it does not prove the completeness of stores, lifetime or indirect target authority. [Observed before/after rows](../archive/experiments/sc-static-calls/native-anonymous-record-20261010.csv).

## Options and trade-offs

Rejecting every projection is conservative and cheap but conceals real dependencies. Selecting a record by its LLVM spelling, equal size or address is easier than graph analysis but can confuse overlapping layouts and changed strides. Assuming the recovered stored target closes the callback would hide the observed unresolved memory flow. [Design function-pointer calls and Verification](../../docs/design.md).

The chosen traversal accepts exactly one complete match in the actual BTF storage graph, requires a zero first GEP index and refuses incomplete/ambiguous graphs. It costs compiler analysis and improves source dependency precision while leaving instructions, Linux effects and stock admission unchanged. Broader offset/stride or alternative-layout cases need their own source argument. The host result supplies neither runtime performance nor stock pointer authority, and APIC/clock effects remain open. [C++ implementation and controls](https://github.com/eunomia-bpf/ebpfos/commit/382f80ff552df03ae1b80ef5379ca07ad4fdb817), [measured limits](../archive/experiments/sc-static-calls/native-anonymous-record.md).

## Decision and rule location

`Analysis::zeroStorageRecord` and `addressField` in [static_calls/pass.cpp](../../tools/componentizer/static_calls/pass.cpp) own this native-field recovery; [test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp) holds the controls. [Design function/type safety and closed target sets](../../docs/design.md) owns the admission obligation. Field discovery is not a verifier permission, a switching protocol or revival of the retired native-import route. [SC report](../archive/experiments/sc-static-calls/native-anonymous-record.md).

## Notice it early

When a direct source GEP loses a native field, compare its physical source record with the complete containing BTF graph before treating it as an unknown cast. Include nested zero-offset positives and shifted, equal-layout and changed-stride negatives. Retain unresolved producers after recovery and report the next barrier; reaching a widely used field does not by itself predict admissions. [Controls and nine paired source rows](../archive/experiments/sc-static-calls/native-anonymous-record.md).

## Related lessons

[Union embedding](union-embedding-type-walk.md), [array-container origin](array-container-origin.md), [unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md), [typed memory](typed-memory-model.md).

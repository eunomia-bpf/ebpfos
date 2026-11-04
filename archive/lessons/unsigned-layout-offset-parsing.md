# Wrapped offsets were parsed in the wrong integer domain

A serialized LLVM offset can contain an unsigned representation of a negative displacement. Parsing that representation as a signed number can lose the access or misclassify it relative to the BTF object extent; neither interpretation establishes a valid field.

## What happened

On 2026-10-05 the first C++ discovery comparison caught i64-wrapped negative offsets being parsed as signed numbers. [713f672a](https://github.com/eunomia-bpf/ebpfos/commit/713f672a) used unsigned parsing and extent comparison so those accesses remained in the excluded-offset inventory. The [whole-linked-IR discovery record](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md#whole-linked-ir-discovery-in-c) reports byte-identical discovery output: 1,605 components and 9,708 field-owner rows, including ambiguous and unassigned cases. Evidence is `results/m3-cpp-port-20261005/discovery-comparison.json`, `discovery-tests.log` and the field summary/table. This was a metadata comparison and host fixture, with zero new unified execution credit.

## Root cause

The reader's integer domain differed from the producer's serialized bit representation. The fix preserved the recorded bits and classified large wrapped values outside the nominal BTF size. This does not change the signed semantics of an original GEP or prove that an excluded access is a Linux memory error; those require its actual base and allocation context.

## Options and trade-offs

Dropping unparsable offsets is cheap but weakens the ownership inventory. Treating a wrapped displacement as an ordinary member risks granting field authority without a matching field. Keeping the full-width representation and an explicit excluded category costs little and preserves the source evidence. Recovering a containing allocation or another base requires additional compiler analysis and may identify a valid source access, but cannot be inferred from the numeric spelling alone. The metadata repair supplied no stock admission or performance gain. Today's [typed-memory design](../../docs/design.md) requires actual member, extent and lifetime facts rather than an ownership guess.

## Decision and rule location

The historical C++ reader preserved unsigned offset bits and excluded offsets outside the nominal layout. [Design memory safety](../../docs/design.md) owns the current obligation to establish valid source accesses. **Open:** complete recovery of allocation/base relationships; the report's excluded category is evidence of missing field attribution, not a proof of source invalidity.

## Notice it early

Compare complete inventories across a reader port, including excluded accesses. Include the largest unsigned values, wrapped negative displacements, zero, and the exact end of the layout; keep field classification separate from allocation bounds.

# LLVM and BTF member numbers did not identify the same field

A field number in LLVM's storage record is not a field number in BTF's source description. Joining them by index can miss a real typed store and leave a false sole-owner assignment even when the object's size and store offset are available.

## What happened

On October 4 at 13:05 UTC, 52ddb957 replaced indexed BTF lookup with a unique member match by byte offset and pointer type in equal-sized layouts. Its host regression used LLVM index five for the BTF ops field at offset zero. The whole status records that recovered stores showed idle_sched_class targeting two object types, removing its sole owner. Assigned tables fell 504→503, corroborated BTF table versions 280→279, imports 14,735→14,730 and BusyBox candidate assignments 572→571 of 1,031. Raw: results/m3-component-offset-field-match-20261004/{comparison.json,link-plan.json}. These are static assignment corrections, not admissions or an execution loss/gain. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/STATUS.md), [source repair and shifted-index control](https://github.com/eunomia-bpf/ebpfos/commit/52ddb957), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/README.md).

## Root cause

The old typed_store implementation required the BTF member at the LLVM index to have the expected bit offset and table-pointer type. It therefore missed matching members at another BTF index. The source repair searches all matching-layout members and requires one (version, field) result. Inference: storage representation and source field enumeration were treated as interchangeable identities. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/STATUS.md), [source repair and shifted-index control](https://github.com/eunomia-bpf/ebpfos/commit/52ddb957), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/README.md).

## Options and trade-offs

Index lookup is cheap but loses genuine Linux stores when storage/source records enumerate fields differently. Matching only offset would confuse union aliases or wrong table-pointer types; matching only names or total size would miss ABI differences. Searching by layout size, exact offset and compatible pointer target costs more type analysis and keeps ambiguity explicit. It preserves Linux's actual field layout and can reduce apparent ownership coverage by exposing multiple targets. No runtime cost was measured; more accurate static matching does not itself establish stock pointer authority or component admission. Today's [Design Types and layouts and Components, data and versions](../../docs/design.md) requires source-exact field and layout identity in the C++ compiler. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/STATUS.md), [source repair and shifted-index control](https://github.com/eunomia-bpf/ebpfos/commit/52ddb957), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/README.md).

For the saved hub inspection, accepting a member ordinal would be a cheap
diagnostic shortcut but would report a different Linux field. Converting
bytes to BTF bits before matching the member repairs the observed unit error;
it does not resolve aliases or establish a unique pointee. Reusing the
historical layout/type match costs analysis and keeps ambiguous results open.
These are inferred engineering alternatives, with no measured runtime cost or
stock admission gain. Source-exact write authority remains required by
[Design Verification](../../docs/design.md#verification).
[Recovered diagnostic and correction](../history/data/sc-hub-binding-effects-20261009.tar.gz.md).

## Decision and rule location

The historical join uses a unique layout/offset/type result rather than shared field numbers. Actual field writes and all layout users remain required by [Design](../../docs/design.md); [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock verification. The recorded index defect was repaired, while exclusive ownership and compiled-provider safety remain open. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/STATUS.md), [source repair and shifted-index control](https://github.com/eunomia-bpf/ebpfos/commit/52ddb957), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/README.md).

## Notice it early

Construct equivalent storage/source records with different field numbers but the same byte location, then add another typed target and a conflicting union member. Compare complete registration destinations before assigning one owner. Keep image-local field IDs and discovery assignments separate from verified write permissions. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/STATUS.md), [source repair and shifted-index control](https://github.com/eunomia-bpf/ebpfos/commit/52ddb957), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/52ddb957/experiments/m3-components/README.md).

## Saved hub diagnostic recurrence, 2026-10-09

The [hub-effects recovery](../history/data/sc-hub-binding-effects-20261009.tar.gz.md) retains `diagnostic-correction.json`: the first host inspection treated a source byte offset as a BTF member index. Its `field_name`/member labels are invalid. The corrected query records `byte_offset` and finds a native member whose bit offset equals that byte offset times eight. Product analysis was unchanged; the correction establishes no binding closure or admission. [Saved diagnostic and prior narrative](../history/data/sc-hub-binding-effects-20261009.tar.gz.inspection.001.csv) preserve the original failure and correction. This is another index/offset identity error, with no new field authority or verifier rule.

Notice this recurrence before trusting a field report: print the storage byte
offset and each candidate's BTF bit offset as separate quantities, then check
the actual pointee and ambiguity. Matching a member number is not that check.
The recovery published on 2026-10-10 in
[9e5c2e33](https://github.com/eunomia-bpf/ebpfos/commit/9e5c2e332f493a2bb549f7d895c5f792f3756c55)
retains the failed diagnostic rather than correcting its labels silently.

## Related lessons

[Function and type authority](function-type-safety-units.md),
[configured BTF layouts](configured-btf-layout-cohort.md),
[field-value safety](px2-field-authority-value-type.md).

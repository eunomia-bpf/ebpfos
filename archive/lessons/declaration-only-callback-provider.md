# A callback declaration was counted as a local provider body

A function named in an ops slot may have only a declaration in the analyzed code. Counting the symbol as a local member/export invents a supplied implementation and hides a real compiled dependency.

## What happened

On October 4 at 22:57 UTC, 41cde869 removed the declaration-only ftrace_stub from struct:ftrace_iterator's local members/exports and recorded it as an import in external-slots.tsv. All other census counts and layout hashes remained unchanged. Raw census/comparison: results/m3-external-slots-20261004/. The source regression verifies that an import-only callback becomes an external slot/import, then adds a definition plus a declaration from another unit and keeps the real definition local. The accompanying four-vCPU migration trial still staged and aborted diagnostic pipe state; it did not execute ftrace_stub through a newly supplied compiled provider or replace pipe methods. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/STATUS.md), [source repair and cross-unit controls](https://github.com/eunomia-bpf/ebpfos/commit/41cde869), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/README.md).

## Root cause

On 2026-10-10 [cc7bba40](https://github.com/eunomia-bpf/ebpfos/commit/cc7bba40c58ae9d1ffea230b7f10e6657d2f4e04) the source-use audit hit the opposite diagnostic restriction:
it refused to trace `ftrace_stub` because canonical IR contains a declaration,
although WK's assembly phase supplies its compiled body. The repaired C++
audit observes symbol uses without claiming a provider. Twelve preceding rows
stay identical; it completes 34 selected roots, of which 30 directly reference
globals with the callback initializer. [Scoped analysis and CSV](../archive/experiments/sc-static-calls/CODE-ADDRESS-IMPORTS.md)
cite `results/sc-code-address-imports-20261010.tar.gz`. This is a host diagnostic
repair, with no new stock admission, closed target set or execution claim.
The selected blocked-root sets have 14/11/9 members, while the root-only audit finds initializer uses in 11/11/8. The remaining four require callee inspection; absence from the root-only result is not absence from their complete closures. [Source-use analysis](../archive/experiments/sc-static-calls/CODE-ADDRESS-IMPORTS.md).

The generator added every assigned table's callback symbols to member_set without using the PPLAN signature record's import/definition kind. The source repair collects all kinds per symbol and excludes a symbol only when its set is exactly import. Inference: symbol presence in a slot was treated as presence of its body. A declaration in one unit must also not erase a genuine definition in another. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/STATUS.md), [source repair and cross-unit controls](https://github.com/eunomia-bpf/ebpfos/commit/41cde869), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/README.md).

## Options and trade-offs

Counting slot symbols directly simplifies discovery but hides unavailable Linux callees. Dropping every symbol with any declaration would lose separately compiled definitions. Aggregating definition/declaration kinds and retaining true external slots as imports costs small graph-analysis effort and preserves source dependencies without fabricating bodies. Typed BTF signatures remain necessary but do not supply implementation or stock admission. Native-call fallback historically exposed missing methods; restoring it today would violate [Design Compilation and Loading and linking](../../docs/design.md), which requires the complete compiled closure. More real callees may increase verification work and text; this correction measured no runtime cost or admission gain. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/STATUS.md), [source repair and cross-unit controls](https://github.com/eunomia-bpf/ebpfos/commit/41cde869), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/README.md).

## Decision and rule location

Historical discovery separates external callback slots from actual local members and exports. [Design Loading and linking](../../docs/design.md) owns real compiled target availability; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful source/execution accounting. The declaration classification defect was repaired; supplying and admitting the actual complete source closure remains open. [Private membership versus exports](component-export-ownership.md) records the different case where a real local body exists but is not publicly callable. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/STATUS.md), [source repair and cross-unit controls](https://github.com/eunomia-bpf/ebpfos/commit/41cde869), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/README.md).

## Notice it early

Use the same slot with a declaration alone, then with a definition in one unit and an import declaration in another. Check members, exports, external slots and imports together. A compatible prototype or unchanged top-line census cannot replace inspection of the actual provider body. [Whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/STATUS.md), [source repair and cross-unit controls](https://github.com/eunomia-bpf/ebpfos/commit/41cde869), [whole README contract](https://github.com/eunomia-bpf/ebpfos/blob/41cde869/experiments/m3-components/README.md).

## Related lessons

[Private membership versus exports](component-export-ownership.md), [unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md), [native caller address escapes](native-caller-address-escapes.md), [source census authority](source-census-authority.md).

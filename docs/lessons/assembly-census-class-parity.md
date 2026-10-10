# Two assembly scanners classified the same instruction differently

An instruction inventory can misrank compiler work when inline assembly and assembly-file scanners use different taxonomies. Correct grand totals can conceal inconsistent class subtotals and stale published prose.

## What happened

On 2026-10-02 [46bddef3](https://github.com/eunomia-bpf/ebpfos/commit/46bddef3) added ADX/BMI integer and shuffle families that had fallen into miscellaneous classes. [160cf343](https://github.com/eunomia-bpf/ebpfos/commit/160cf343) corrected 12 non-prefix mnemonic disagreements, including call/return, machine-state and bit-test instructions. [ca58be9b](https://github.com/eunomia-bpf/ebpfos/commit/ca58be9b) corrected sized x87, movnti, cache-flush and verw classification. Their commit bodies retain before/after subtotals; the grand total stayed 42,414. On 2026-10-03 [30d44313](https://github.com/eunomia-bpf/ebpfos/commit/30d44313) corrected three stale STATUS prose numbers. Records: [assembly inventory status](../history/retired-experiments/a-asm/STATUS.md), [cross-surface analysis](../history/retired-experiments/a-asm/SUMMARY-cross-surface.md), [form coverage](../history/retired-experiments/a-asm/SUMMARY-form-coverage.md).

## Root cause

The commit bodies identify duplicated classification rules and reports. Inference: a stable overall count masked changing labels, while prose was maintained separately from structured scan results.

## Options and trade-offs

Independent scanners are convenient for different source formats but need a shared instruction meaning and explicit treatment of prefixes. Cross-surface controls expose disagreement with little execution cost. A census remains an observation: class membership does not establish lifting, stock admission or executed frequency. Today's [Design LLVM MC compilation and whole-image failure clusters](../design.md) supplies actual instruction semantics and repair priorities; further inventory work cannot replace it. No kernel or performance improvement follows from a label correction.

## Decision and rule location

The observed classes and prose were corrected; the old scans are historical evidence. [Design Measurement](../design.md) and [implementation](../implementation.md) prioritize actual compiler failures and defer new censuses.

## Notice it early

Compare the same opcode and prefixes across both source surfaces. Check subtotals as well as totals, and regenerate narrative counts from current data before publishing them.

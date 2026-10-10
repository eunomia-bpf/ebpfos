# Two assembly scanners classified the same instruction differently

An instruction inventory can misrank compiler work when inline assembly and assembly-file scanners use different taxonomies. Correct grand totals can conceal inconsistent class subtotals and stale published prose.

## What happened

On 2026-10-02 [46bddef3](https://github.com/eunomia-bpf/ebpfos/commit/46bddef3) added ADX/BMI integer and shuffle families that had fallen into miscellaneous classes. [160cf343](https://github.com/eunomia-bpf/ebpfos/commit/160cf343) corrected 12 non-prefix mnemonic disagreements, including call/return, machine-state and bit-test instructions. [ca58be9b](https://github.com/eunomia-bpf/ebpfos/commit/ca58be9b) corrected sized x87, movnti, cache-flush and verw classification. Their commit bodies retain before/after subtotals; the grand total stayed 42,414. On 2026-10-03 [30d44313](https://github.com/eunomia-bpf/ebpfos/commit/30d44313) corrected three stale STATUS prose numbers. Records: [assembly inventory status](../history/retired-experiments/a-asm/STATUS.md), [cross-surface analysis](../history/retired-experiments/a-asm/SUMMARY-cross-surface.md), [form coverage](../history/retired-experiments/a-asm/SUMMARY-form-coverage.md).

On 2026-10-03 [2c015436](https://github.com/eunomia-bpf/ebpfos/commit/2c015436) made the `.S` table case-insensitive: lowercasing its input had left uppercase-only alternatives dead, sending about 196 sites into miscellaneous. The [whole assembly status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/a-asm/STATUS.md) retains the undercounted barrier/context/page-table/stack/per-CPU classes. A separate metadata class had already removed symbol/frame/CFI directives from machine-operation subtotals. Early controls must pair executable macro spellings with lowercase instructions and distinguish emitted instructions from source annotation tokens. These fixes change inventory labels, not stock admission or executed frequency.

Two earlier October 2 repairs expose the duplicated taxonomy: [ca16363e](https://github.com/eunomia-bpf/ebpfos/commit/ca16363e) moved ordinary data/branch/ALU instructions out of miscellaneous inline classes, and [a868fdad](https://github.com/eunomia-bpf/ebpfos/commit/a868fdad) aligned SIMD, port-I/O and crypto rules with the frozen assembly-file table. Total sites stayed 42,414. On October 3 [b8c6a696](https://github.com/eunomia-bpf/ebpfos/commit/b8c6a696) corrected a distinct coverage interpretation: eight table mnemonics with no inline site were said to occur only inside multi-instruction forms, although each led a table row. Two, btsq and ud2, occurred on the assembly-file surface; six occurred on neither surface. [The whole form report](../history/retired-experiments/a-asm/SUMMARY-form-coverage.md) preserves that distinction. Absence from one corpus cannot establish a different form of occurrence.

## Root cause

The commit bodies identify duplicated classification rules and reports. Inference: a stable overall count masked changing labels, while prose was maintained separately from structured scan results.

Inference from the reverse-direction repair: a set difference was assigned an unmeasured explanation instead of following the actual rows and source surfaces. This adds a reporting error to the shared-taxonomy defect; the counts did not imply the original prose. [b8c6a696](https://github.com/eunomia-bpf/ebpfos/commit/b8c6a696).

## Options and trade-offs

Independent scanners are convenient for different source formats but need a shared instruction meaning and explicit treatment of prefixes. Cross-surface controls expose disagreement with little execution cost. A census remains an observation: class membership does not establish lifting, stock admission or executed frequency. Today's [Design LLVM MC compilation and whole-image failure clusters](../design.md) supplies actual instruction semantics and repair priorities; further inventory work cannot replace it. No kernel or performance improvement follows from a label correction.

Explicitly separating no inline occurrence, assembly-file occurrence and no source occurrence costs a small report join and preserves the actual inventory. Inventing a form explanation is cheaper but misdirects compiler work. Mnemonic overlap still does not establish operand, flag or section semantics; actual MC lowering and stock load controls remain necessary. None of these report corrections demonstrates Linux execution or performance. [Form report](../history/retired-experiments/a-asm/SUMMARY-form-coverage.md), [design](../design.md).

## Decision and rule location

The observed classes and prose were corrected; the old scans are historical evidence. [Design Measurement](../design.md) and [implementation](../implementation.md) prioritize actual compiler failures and defer new censuses.

## Notice it early

Compare the same opcode and prefixes across both source surfaces. Check subtotals as well as totals, and regenerate narrative counts from current data before publishing them.

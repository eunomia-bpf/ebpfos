# Two assembly scanners classified the same instruction differently

An instruction inventory can misrank compiler work when inline assembly and assembly-file scanners use different taxonomies. Correct grand totals can conceal inconsistent class subtotals and stale published prose.

## What happened

On 2026-10-02 [46bddef3](https://github.com/eunomia-bpf/ebpfos/commit/46bddef3) added ADX/BMI integer and shuffle families that had fallen into miscellaneous classes. [160cf343](https://github.com/eunomia-bpf/ebpfos/commit/160cf343) corrected 12 non-prefix mnemonic disagreements, including call/return, machine-state and bit-test instructions. [ca58be9b](https://github.com/eunomia-bpf/ebpfos/commit/ca58be9b) corrected sized x87, movnti, cache-flush and verw classification. Their commit bodies retain before/after subtotals; the grand total stayed 42,414. On 2026-10-03 [30d44313](https://github.com/eunomia-bpf/ebpfos/commit/30d44313) corrected three stale STATUS prose numbers. Records: [assembly inventory status](../history/retired-archive/history/retired-experiments/a-asm/STATUS.md), [cross-surface analysis](../history/retired-archive/history/retired-experiments/a-asm/SUMMARY-cross-surface.md), [form coverage](../history/retired-archive/history/retired-experiments/a-asm/SUMMARY-form-coverage.md).

On 2026-10-03 [2c015436](https://github.com/eunomia-bpf/ebpfos/commit/2c015436) made the `.S` table case-insensitive: lowercasing its input had left uppercase-only alternatives dead, sending about 196 sites into miscellaneous. The [whole assembly status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/a-asm/STATUS.md) retains the undercounted barrier/context/page-table/stack/per-CPU classes. A separate metadata class had already removed symbol/frame/CFI directives from machine-operation subtotals. Early controls must pair executable macro spellings with lowercase instructions and distinguish emitted instructions from source annotation tokens. These fixes change inventory labels, not stock admission or executed frequency.

Two earlier October 2 repairs expose the duplicated taxonomy: [ca16363e](https://github.com/eunomia-bpf/ebpfos/commit/ca16363e) moved ordinary data/branch/ALU instructions out of miscellaneous inline classes, and [a868fdad](https://github.com/eunomia-bpf/ebpfos/commit/a868fdad) aligned SIMD, port-I/O and crypto rules with the frozen assembly-file table. Total sites stayed 42,414. The separate reverse-direction reporting error is recorded in [assembly form coverage](assembly-form-coverage-set-direction.md).

The complete October 2 revisions distinguish three concrete earlier repairs. At 04:40 UTC [3d812cb8](https://github.com/eunomia-bpf/ebpfos/commit/3d812cb8) separated assembler directives: context-switch occurrences moved 124→80 and page-table occurrences 2→1 without changing the grand total. At 04:58 [b0e2061f](https://github.com/eunomia-bpf/ebpfos/commit/b0e2061f) moved inline push/pop to the assembly-file stack class, changing arch inline context-switch sites 90→19 while retaining 1,440 sites. At 05:22 [974c9dda](https://github.com/eunomia-bpf/ebpfos/commit/974c9dda) separated symbol/frame/CFI annotation macros: arch entry 2,261→1,109, stack 1,567→1,252, with 1,467 metadata occurrences. These are classification corrections, not removed Linux operations. [Whole status after the metadata repair](https://github.com/eunomia-bpf/ebpfos/blob/974c9dda/experiments/a-asm/STATUS.md).

## Root cause

The commit bodies identify duplicated classification rules and reports. Inference: a stable overall count masked changing labels, while prose was maintained separately from structured scan results.


An additional distinction was missing between tokens that emit machine work and tokens that describe symbols or unwind state. Inference: mixing those with executable helpers inflated the apparent compiler work even when the counted source stream was stable. [Directive repair](https://github.com/eunomia-bpf/ebpfos/commit/3d812cb8), [metadata repair](https://github.com/eunomia-bpf/ebpfos/commit/974c9dda).

## Options and trade-offs

Independent scanners are convenient for different source formats but need a shared instruction meaning and explicit treatment of prefixes. Cross-surface controls expose disagreement with little execution cost. A census remains an observation: class membership does not establish lifting, stock admission or executed frequency. Today's [Design LLVM MC compilation and whole-image failure clusters](../../docs/design.md) supplies actual instruction semantics and repair priorities; further inventory work cannot replace it. No kernel or performance improvement follows from a label correction.


Keeping directives and unwind metadata in separate observed classes preserves evidence at small reporting cost; dropping all uppercase macros would also discard executable Linux helpers. Decoding the configured emitted instructions requires more compiler effort and retains actual source behavior under stock checks. A single total cannot distinguish those cases or predict runtime cost. [Metadata repair and retained executable helpers](https://github.com/eunomia-bpf/ebpfos/commit/974c9dda), [design](../../docs/design.md).

## Decision and rule location

The observed classes and prose were corrected; the old scans are historical evidence. [Design Measurement](../../docs/design.md) and [implementation](../../docs/implementation.md) prioritize actual compiler failures and defer new censuses.

## Notice it early

Compare the same opcode and prefixes across both source surfaces. Check subtotals as well as totals, and regenerate narrative counts from current data before publishing them. Include a layout directive, a symbol/CFI annotation, an executable uppercase helper and inline push/pop; each must retain its actual role across source surfaces. [Original class repairs](https://github.com/eunomia-bpf/ebpfos/blob/974c9dda/experiments/a-asm/STATUS.md).

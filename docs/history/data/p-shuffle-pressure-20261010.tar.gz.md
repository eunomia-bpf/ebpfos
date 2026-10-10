# Withheld shuffle rewrites increase spill pressure

Recorded from `results/p-shuffle-pressure-20261010.tar.gz`. P compares shared shuffle outlining, constant-mask byte selection/local folding and BSWAP candidates using LLVM 18.1.3, canonical `20261006-2d3e88d9f` inputs in place and frozen WK `110731` backend stages. The [outcomes](p-shuffle-pressure-20261010.tar.gz.outcomes.csv) retain all named MC body verdicts and setup failures; [scoped compilation](p-shuffle-pressure-20261010.tar.gz.scoped-compilation.csv) retains SHA RORX backend trials and scheduling controls.

The candidates retain the same image definitions, aliases and unavailable bodies, while outlining adds a private IR helper. SHA RORX still exceeds the unchanged BPF frame limit; the proposed rewrites increase spills and scheduling controls do not rescue it. No product rule is retained, no stock load or differential KVM execution occurs, and these host-only trials supply no whole-image gain. Core descriptor and CPU/context obligations remain open in the completed WK evidence cited by the producer.

The raw also preserves the [erased builder insertion-point crash](../../lessons/irbuilder-insertion-point-erased-by-rewrite.md), [large SmallVector element build refusal](../../lessons/smallvector-large-record-needs-explicit-capacity.md), and CSV CRLF publication failure repaired to LF with identical parsed cells. The existing [CSV lesson](../../lessons/csv-writer-git-whitespace.md) covers that formatting trap; this extract writes LF directly.

Current assessment: fewer apparent shuffle operations do not establish cheaper BPF code or verifier work. The [producer report](../../../experiments/p-asm-files/BATCH.md) correctly withholds these candidates. No original source execution, admission, kernel boot or current WK credit follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

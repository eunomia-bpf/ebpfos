# v-record-fragments-20261010

Recorded from `results/v-record-fragments-20261010`. Storage, date and raw status are in the [index](INDEX.md).

This is host preparation for debugging record fragments in the ABI pass. Clang++ 18 builds `tools/componentizer/abi_debug_pass.cpp` as a shared pass, and the frozen unit extractor selects function IDs 9101 and 9110 from WK `20261010T132432Z` prepared IR. Both saved commands return zero. The [command extract](v-record-fragments-20261010.commands.csv) preserves the exact input path, selection, compiler arguments and return status.

No lowering comparison, stock-verifier verdict or guest execution is retained in this arrival snapshot. Successful construction and extraction remain host diagnostics; they do not show the record-fragment repair works. Raw is held while the owning workstream completes the experiment.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-record-fragments-20261010.001.csv](v-record-fragments-20261010.001.csv).

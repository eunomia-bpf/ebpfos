# Keep mandatory cause rows when adding the hub board

Raw: `results/wk-20261012T115821Z/mandatory-cluster-display/`. [CSV extract](wk-20261012T115821Z-mandatory-cluster-display.csv).

The full report's `page_clusters` already selects explicit dependency-not-compiled, inline-assembly and unimplemented-opcode rows, including zero rows for resolved categories. Adding the hub board then truncates the table to nine causes and restores only the opcode row. A host counterexample feeds the actual report selector thirty higher-ranked ordinary causes: its explicit zero dependency and inline-assembly rows disappear during compaction, while the opcode zero survives. Compressed original renderer, input page and failing-presence observation remain here.

The compactor now preserves all three mandatory categories beyond its ordinary nine-row cutoff, in their original cause-only order and with unchanged counts/owners. The positive readback preserves all three zero rows and still omits the ordinary tenth cause. Raw failure partitions, idiom breakdowns, blocker rankings and verdicts are unchanged; display-only zeros do not invent failures.

Forty-two focused host controls pass, including the new report-selector/board integration control, existing table-rank and opcode-zero controls, and scoped-board preservation controls. Tested sources/logs and before/after page bytes remain compressed. This fixes report rendering only, with no new compiler or KVM call. The active full controller remains compiling; its later report imports this helper without a restart. Scoped children already running may finish with their captured helper; subsequent children use the new compactor.

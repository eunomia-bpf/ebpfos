# Finished raw-output retirement

After analysis and all small extracts were pushed in `f2ee6ab3b`, remove only
`results/proto-sched-word-extraction-width-20261016-01/`.

The deletion removes 358 files, 101,890,916 logical bytes and 103,133,184
allocated file bytes. The expanded work had first been losslessly compressed
and checked. Before deletion, the analysis and key CSV bytes matched the pushed
commit and no process had an open file or mapped range beneath this directory.
Canonical RT IR, BTF, images and build trees were read in place and retained.
PX2 retains zero owned `.build` trees. [Byte record](cleanup.csv).

Instruction ledgers, body counts, controls, native/base/move scalar results,
actual entry bytes, switch journal, exact failures and compiler handoff remain
committed beside the analysis. Raw paths in those documents name the historical
run; their contents are now retired. No new guest or measurement occurred.

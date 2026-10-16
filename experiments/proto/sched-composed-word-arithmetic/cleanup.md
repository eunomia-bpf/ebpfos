# Finished raw-output retirement

After analysis and extracts were pushed in `aa03b8ec1`, remove only
`results/proto-sched-composed-word-arithmetic-20261016-01/`.

Deletion removes 326 files, 124,492,196 logical bytes and 125,620,224 allocated
file bytes. Expanded work was first losslessly archived and checked. Before
retirement, analysis/key extracts matched the pushed commit and no process had
an open file or mapped range under this directory. RT's canonical IR, BTF,
images, prepared objects and build trees remain in place. PX2 retains zero
owned `.build` trees. [Byte record](cleanup.csv).

Complete native/JIT/caller instruction ledgers, source effects, allocation
controls, composed/early/late scalar results, actual entry bytes, switch journal
and exact U/V/P/RT handoff remain committed. Raw paths identify the historical
run; those contents are now retired. No new guest, timing or compiler change.

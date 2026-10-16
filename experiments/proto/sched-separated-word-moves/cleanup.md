# Finished raw-output retirement

After analysis and extracts were pushed in `cd3ddeec4`, remove only
`results/proto-sched-separated-word-moves-20261016-01/`.

Deletion removes 293 files, 104,271,818 logical bytes and 105,291,776 allocated
file bytes. Expanded work was first losslessly archived and checked. Before
retirement, analysis/key extracts matched the pushed commit and no process had
an open file or mapped range under this directory. RT's canonical IR, BTF,
images, prepared objects and build trees remain in place. PX2 retains zero
owned `.build` trees. [Byte record](cleanup.csv).

Complete native/JIT/caller ledgers, instruction windows, machine controls,
scalar comparisons, source effects, entry bytes, switch journal and exact
U/V/P/RT handoff remain committed. Raw paths identify the historical run;
those contents are now retired. No new guest, timing or compiler change.

# RT published-output retirement, 2026-10-17

After the analyses and CSVs were pushed, RT removed 773 paths across 37 published
RT result scopes and two owned/transferred build paths: 112,534 regular files,
1,147,334,656 allocated regular-file bytes. Counts use unique inodes, not net
filesystem reclamation. No live process references matched the selected paths.
[Per-path receipt](published-raw-retirement-20261017.csv).

The removed outputs are compressed logs and completed KVM/code directories.
Their deep raw paths in earlier reports are now historical and unavailable;
published analyses and small extracts remain. Other preparation diagnostics,
canonical artifacts, images, input tables and source/IR archives stay. No
foreign output or uncommitted file was removed.

The transferred `.build/pp-handoff-20261017` and the new
`.build/rt-whole-scheduler-20261016-01/pp-waiter` scratch were removed after
`e63934b06` was pushed. Before deletion, all nine waiter guest tables reproduced
byte-for-byte. Its exact replay bundle was checked against the transferred
bundle, then retained at `results/rt-pp-waiter-20261017-01/replay-inputs.tar.gz`,
alongside the source archive, command/identity records and deletion recipe.
Its native/compiled raw directories and serial/output payloads are retired.
The report reader now needs a recreated run for full guest extraction.

All 352 current canonical function objects, bitcodes and authority tables,
plus both current image files, were hashed before and after removal: all
1,058 files remain byte-identical. The two reusable RT roots remain:
`.build/rt-scheduler-frontier-20261015-07` and
`.build/rt-whole-scheduler-20261016-01`. This changes no runtime, admission,
linkage, timing, verifier or source-safety result.

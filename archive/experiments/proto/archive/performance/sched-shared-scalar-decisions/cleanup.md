# Finished raw retirement

Analysis, instruction ledgers, functional CSVs and U/V/P/RT handoff were
pushed in `84eff4c49f3b887299292674625e52867975acb7`. After verifying that all owned
prototype files match that commit and no process has an open file or mapped
region under this exact raw directory, removed only
`results/proto-sched-shared-scalar-decisions-20261016-01/`: 484 files, 317744968 logical bytes,
319410176 allocated file bytes. See [cleanup.csv](cleanup.csv).

This retires the compressed derived work archive and completed raw outputs
cited by the analysis, including the availability audit. No canonical IR,
BTF, image, retained RT input or other workstream output was removed. Active readers0;
owned `.build` trees0. The committed recipe reads retained inputs in place.

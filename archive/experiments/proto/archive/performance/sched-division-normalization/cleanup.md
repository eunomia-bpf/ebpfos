# Finished raw retirement

Analysis, instruction ledgers, functional CSVs and U/V/P/RT handoff were
pushed in `f998d82763b899daf60111f3e34f66b124346c8e`. After verifying that all owned
prototype files match that commit and no process has an open file or mapped
region under this exact raw directory, removed only
`results/proto-sched-division-normalization-20261016-01/`: 463 files, 286303718 logical bytes,
287899648 allocated file bytes. See [cleanup.csv](cleanup.csv).

This retires the compressed derived work archive and completed raw outputs
cited by the analysis. No canonical IR, BTF, image, retained RT input or
other workstream output was removed. Active readers0; owned `.build` trees0.
The committed recipe reads retained inputs in place.

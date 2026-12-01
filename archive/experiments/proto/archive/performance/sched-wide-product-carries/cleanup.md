# Finished raw retirement

Analysis, instruction ledgers, arithmetic results and exact U/V/P/RT handoff
were committed and pushed in `c7ed97a6ee45d8d7286433757e7c00feeac2cd6f`. After verifying that all owned
prototype files match that commit and no process has an open file or mapped
region under this exact raw directory, removed only
`results/proto-sched-wide-product-carries-20261016-01/`: 789 files, 320926141 logical bytes,
323616768 allocated file bytes. See [cleanup.csv](cleanup.csv).

This includes the compressed derived work archive and all completed raw
outputs cited by the analysis. No canonical IR, BTF, image, retained RT input
or other workstream output was removed. Active readers0; owned `.build` trees0.
The committed reproduction reads retained inputs in place.

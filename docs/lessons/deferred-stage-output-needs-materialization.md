# A cached stage output was not yet a file

The [late native-import replay/CSV](../../experiments/p-asm-files/native-reconcile-20261016/analysis.md)
first read `loop-checks.bc` in a completed-stage callback and raised
`FileNotFoundError`, although the stage succeeded. WK's cache can retain a
successful output in memory until another compiler process consumes it.

`Cache.file(path)` supplies that output's content identity without requiring
a disk file; `Cache.materialize(path)` supplies bytes to an external reader.
The corrected focused replay uses these existing interfaces. No cache API,
compiler rule or verifier check changes. The initial reader exception is a
harness failure, not a rejected Linux body; its compressed log remains in
`results/p-native-reconcile-20261016/` until publication and retirement.

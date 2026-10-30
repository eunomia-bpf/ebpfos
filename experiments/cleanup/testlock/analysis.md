# Full-suite test lock

Question: can the full test target share one lock while focused tests remain independent?

The operator explicitly approved TESTLOCK on 2026-10-30, requiring one shared lock for full test runs. The `Makefile` test recipe creates the requested lock directory and runs its existing host and compiler targets under `flock --close`. The test targets are invoked inside the lock, rather than as prerequisites that Make could start before taking it. Recursive Make preserves command-line options and its jobserver.

Setup: the shared host checkout, its Makefile, and temporary command probes. No kernel or guest is involved in the lock controls. Concurrent real `make test` invocations used short probe commands instead of the suites to expose overlap. The same probes exercised direct focused targets while the full-suite lock was held, and a failing command checked exit propagation. These controls establish Make target behavior, not compiler or kernel execution.

| Check | Result |
| --- | --- |
| Concurrent full targets | Serialized |
| Focused targets while the lock is held | Completed |
| Failing test command | Failure reached the caller |
| Full repository suite | Pass |

The lock has no timeout or refusal path: other full runs wait. `flock --close` keeps the lock descriptor out of test descendants so a background child cannot retain it after the owning Make finishes. Tests started before this change cannot be retroactively locked. An interrupted validation attempt ended before completion; it is not reported as a passing run. Raw controls and test output are under `results/cleanup-testlock/`; the CSV records the outcomes.

Conclusion: the focused controls demonstrate the requested serialization and independent focused targets. The shared full run passed both host and compiler suites with this Makefile. Its raw log is retained as `results/cleanup-testlock/shared-make-test.log`; the redundant waiting CLEANUP run was cancelled after that success. This change adds no kernel-build or guest limit and makes no coverage claim.

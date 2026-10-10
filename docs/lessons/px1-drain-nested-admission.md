# Draining an admitted call can depend on a closed entry

The [native KVM prototype](../../experiments/proto/drain-nested-admission/README.md)
closed an entry gate while an admitted parent needed a descendant before
returning. A manager waited for active=0 before publication and ordinary
reopening. Closing every entry stalled both direct and delegated paths in all
16 cases. Same-task permission cleared eight direct cases but still stalled
eight delegated cases. Explicit fixture-supplied descendant permission cleared
both paths in 16 cases while unrelated callers remained blocked.

The 24 stalled snapshots had an active parent, an actual nested entry on the
closed wait queue and no publication after the 3 or 20 ms observation window.
Each completed after a diagnostic override admitted only the descendant with
the old generation. The finite observations are not an unbounded-hang proof;
the unchanged policy's cycle follows from the code's dependencies: manager
waits for parent, parent waits for descendant, descendant waits for reopening
after publication.

Excluding fresh arrivals and excluding continuations of admitted work are
different operations. A switch must account for the work an old call needs to
finish, including dependencies on other tasks. Same-task depth alone did not
describe delegation. The explicit permission is a narrow control with a
parent-held lifetime; arbitrary propagation, detached work, multi-component
cycles and safe code retirement remain outside this experiment.

[Analysis and raw path](../../experiments/proto/drain-nested-admission/analysis.md)
and the adjacent [50-record CSV](../../experiments/proto/drain-nested-admission/measurements.csv)
retain queue/count states, tags and intervals for all 48 cases. Raw remains
under `results/px1-drain-nested-admission-20261010a/`. This extends the
[entry-gate prototype](../../experiments/proto/quiescent-entry-gate/README.md).

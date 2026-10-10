# Skipping a test suite did not make its unreadable fixtures disposable

Packaging can change an upstream oracle by omitting unreadable fixtures that a supposedly skipped suite still touches.

## What happened

On 2026-07-29 [233688d1](https://github.com/eunomia-bpf/ebpfos/commit/233688d1) records a zero-exit Spindle launcher with `readlink(hello_.py) expected error 22. Got error 2`. Four write-only fixtures had been omitted; `--nompi` skipped exec/stat tests but still ran readlink tests. [The failed record](https://github.com/eunomia-bpf/ebpfos/blob/233688d1/docs/tmp/2026-07-29-spindle-hpc-staging-preflight-attempt-2.md) retains the raw attempt and corrects an earlier claim that the adapter already inspected stderr.

## Root cause

The packager’s access permissions and an overly broad assumption about skipped tests changed required file existence.

## Options and trade-offs

Reconstructing the two relevant files from upstream `hello.py`, transporting them readably and restoring exact guest modes preserved source bytes and errno semantics at modest setup effort. Dropping the check would weaken the oracle. The adapter also needed explicit stderr/runner-status capture; launcher zero alone was insufficient. These historical repairs preserve P4, alter no stock verification, and establish no performance result.

## Decision and rule location

The historical packaging/adapter repair lives in the cited commit. [AGENTS.md](../../AGENTS.md) owns accurate failed-run reporting.

## Notice it early

Inspect actual source accesses and transport permissions; compare fixture bytes and guest modes before executing the upstream command.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [workload artifact path bases](workload-artifact-path-bases.md).

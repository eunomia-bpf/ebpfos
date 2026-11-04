# A retained artifact path exceeded the UNIX socket name budget

A build or result path valid as a filesystem pathname can exceed the smaller pathname budget for an AF_UNIX socket. Long task directories can make a socket test fail before its intended permission behavior.

## What happened

The [July 1 Sandlock reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-branchfs-sandlock-workload-reproduction.md) records nine named UNIX-socket failures after the checkpoint logging repair. Rerunning that subset with short `CARGO_TARGET_DIR=/tmp/sl-t` removed the path-length obstacle: four allow-path tests passed, while five deny-path tests still incorrectly allowed the operation. Raw: `results/reproduction/2026-07-01-official-workloads/sandlock/sandlock-core-named-unix-short-target.log`. The path repair did not establish full sandbox conformance.

## Root cause

Socket names derived from the long test/build location exceeded the AF_UNIX pathname limit. This is the report’s direct diagnosis; remaining denial failures were independent observations.

## Options and trade-offs

A short task-owned socket/build directory preserves the tested pathname operation at low effort while raw logs can remain under the retained result root. Abstract sockets change naming and permission semantics and cannot silently replace pathname-socket tests. Disabling the failing cases loses coverage. This infrastructure choice affects neither stock BPF limits nor current compiler runtime performance.

## Decision and rule location

The historical diagnostic shortened the target path and kept the five deny failures explicit. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest scope; [design P4](../../docs/design.md) requires preserving source semantics.

## Notice it early

Check the complete derived socket path, including task/build suffixes, before binding. Diagnose length failures separately from authorization outcomes and rerun the same allow/deny cases after repair.

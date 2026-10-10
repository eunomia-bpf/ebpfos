# Different source directories changed the build oracle

A byte comparison can fail because the two builds embed different source paths. That is a real observable input difference, even if the intended experiment concerns only pathname selection.

## What happened

The 2026-06-16 [W1 macrobench implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w1-build-macrobench-implementation.md) records a modified-kernel KVM failure in `results/phase1/20260616T-w1-build-macrobench-smoke-v1/`: Redis preprocessing embedded redis-baseline-src versus redis-policy-src through __FILE__/assert strings. Nginx passed. Replaying both conditions on the same source tree repaired the named oracle; v3 passed its one-sample checks, followed by [twenty samples](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w1-build-release-repetition-run.md). These were preprocessing observations, not complete compiled-kernel equivalence or stock admission.

The earlier [June 15 release replay](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w1-release-binary-replay-implementation.md) also encountered differing Redis binary hashes: the report diagnosed wall-clock release-header identifiers, debug source paths and linker build IDs. It fixed SOURCE_DATE_EPOCH=0 and stripped debug sections and .note.gnu.build-id from the saved executables before comparing. The normalized Redis/nginx pairs matched under `results/phase1/20260615T-parent-key-poc/`. That was a deliberate normalized-output witness, not byte equality of every original output or a license to remove observable __FILE__/assert strings from Linux. Matching source paths and declared build metadata avoids changing the oracle; normalization narrows the comparison and must state which observations were excluded.

## Root cause

The harness changed source-directory identity together with the mechanism being compared; the retained output diff identifies that cause.

## Options and trade-offs

Using separate trees isolates mutations but changes source-visible paths. Reusing one tree preserves those paths and requires restoring the declared initial state between conditions. Compiler path-remapping flags can make separate builds comparable only if both actual build recipes use the same mapping; deleting strings from the oracle conceals a source observation. These choices cost harness effort and preserve the same-source native comparison required today. Stock admission is a separate measurement; no product speedup follows from this repair.

## Decision and rule location

The historical harness used the same source tree. [Design P4 and Measurement](../design.md) owns faithful source behavior and the separately run native oracle; [AGENTS.md Execution evidence](../../AGENTS.md) owns the scope of the result. The pathname-selection route is retired.

## Notice it early

Inspect the first differing bytes before blaming the compiled operation. Check embedded filenames, build directories and generated identifiers, while keeping the source observations intact.

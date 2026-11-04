# A selected current directory did not retain the lookup spelling

A pathname lookup may select a lower directory object whose reconstructed current-directory path differs from the original logical spelling. Requiring equal strings can reject correct object selection.

## What happened

The July 29 [source-task attempt 2 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-agent-workspace-source-task-rq1-preflight-attempt-2-review.md) found both concurrent Click tasks had the intended 40/0 and 39/1 outcomes and source/test objects, but failed cwd_is_logical_root. namei_ext_apply_target replaced nd->path and marked the walk jumped; getcwd reconstructed that lower object. V1 retained only a false boolean, so the actual cwd string was not observed. Schema V2 saved the string and checked cwd/logical-root/assigned-root device and inode. [Attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-agent-workspace-source-task-rq1-preflight-attempt-3.md) passed the full workflow. Raw roots end in 20260729T-agent-source-task-preflight02/ and ...preflight03/ under results/experiments/agent-workspace-source-task-rq1-preflight/.

## Root cause

The oracle confused pathname spelling with resolved object identity. The expected lower-path reconstruction follows source semantics; the first run’s exact cwd bytes remain unknown.

## Options and trade-offs

Object-identity comparisons preserve the actual Linux selection semantics with small observation effort. Requiring one spelling would demand a different namespace or reconstruction contract and would change this experiment. Keeping the raw string aids diagnosis without making it the wrong correctness predicate. Stock admission says nothing about cwd spelling, and no performance result follows. Today’s all-compiled kernel must retain Linux object and namespace semantics rather than repair an oracle through native pathname substitution.

## Decision and rule location

The historical oracle was repaired and the bounded source-task workflow passed. [Design Measurement](../../docs/design.md) owns the native Linux oracle; [AGENTS.md Execution evidence](../../AGENTS.md) prevents claiming unrecorded values.

## Notice it early

Compare what chdir stores with what getcwd reconstructs. Record the actual string and object identity before deciding whether logical spelling is part of the required contract.

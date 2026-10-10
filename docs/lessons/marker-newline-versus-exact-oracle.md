# A successful action wrote markers the exact oracle rejected

An extra newline in a synchronization marker can make a successful application fail an exact string oracle. The controller and generated action need the same byte contract.

## What happened

The [July 28 attempt-3 record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-build-action-rq2-kvm-preflight-attempt-3.md) retains `results/experiments/build-action-rq2-preflight/20260729T024914Z-build-action-rq2-preflight-v3/`: both Bazel builds succeeded, then the runner reported EIO. The generated started/ready/finished writes used printf with a newline; path_text_equals expected sample_id alone. Source and captured binary made that mismatch deterministic, but the failed root did not retain the temporary marker bytes. The repair removed the marker newline and retained the actual two-line result format. It passed host build and source-template checks; the exhausted historical preflight budget meant no immediate KVM validation was reported.

## Root cause

The producer emitted a different byte representation from the consumer’s exact comparison. The diagnosis is source-backed; the actual marker bytes were not preserved in this failed run.

## Options and trade-offs

Using one exact marker format costs little and preserves the action. Trimming whitespace accepts more encodings but can hide malformed identifiers; it needs an explicit contract. Saving marker bytes and child status improves diagnosis at negligible orchestration cost. Neither fix changes Linux or stock verification, and an unexecuted guest repair supplies no comparison result.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns raw failures and observed checks; [design Measurement](../design.md) owns faithful independent outcomes. The historical workload route was retired; these runner repairs establish no stock compilation or product speed.

## Notice it early

Execute generated marker writes and compare their exact bytes before a long run. Separate control markers from application output, which may legitimately be newline-delimited.

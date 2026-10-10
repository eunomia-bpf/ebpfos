# A suite passed direct boot files as the nested-evidence count

A shared validator parameter can be misused when its meaning is unclear: the total number of boot observations is not the count of additional nested observation files.

## What happened

The July 29 [FxMark readdir attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-rq2-fxmark-readdir-kvm-preflight-attempt-2.md) completed five guest boots and 20 passing cells, then failed collection. The suite passed five direct observations as the optional nested-file count; actual observations were at depth two and the nested count was zero. Removing that optional argument preserved direct-file, boot, matrix and attribution checks. Raw results/experiments/fxmark-readdir-preflight/20260729T080444Z-fxmark-readdir-preflight-v2/ stayed running and excluded from formal performance. A diagnostic copy supported review, not a rewritten original run.

The preceding July 28 [suite convergence](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-suite-infrastructure-convergence.md) records the inverse layout failure: the common validator’s zero-nested default prohibited Checkpoint/Restore’s three intentional condition-level observations. It added an explicit exact count of three for that suite while preserving direct-file validation and rejecting nested boot records. Eighteen host infrastructure checks covered valid and invalid counts. A layout-specific exception for actual semantic records costs a small interface contract; a blanket recursive allowance would recreate the unchecked-boundary problem. This was a validator blocker, not a new guest result.

## Root cause

The caller interpreted an optional tree-layout parameter as a total population count, while the shared helper used it only for deeper suite-specific records.

## Options and trade-offs

Omit the optional nested count for direct-only suites, with little effort and no lost direct validation. Name separate parameters for actual layout meanings to reduce future confusion. A blanket prohibition of nested observations would reject legitimate suite records; accepting arbitrary nested files can recreate [the unchecked-boundary defect](recursive-evidence-count-versus-direct-validation.md). This host finalization repair changes neither Linux execution nor stock admission and creates no new speed result. Today’s measurement must preserve the actual validated population.

## Decision and rule location

The historical caller was repaired and later formal execution used fresh roots. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own immutable raw failures and distinct finalization status.

## Notice it early

Write down the depth and meaning of each count at a shared-helper call. Expand a minimal complete direct-only layout before an expensive guest matrix.

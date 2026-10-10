# A completed workload emitted the final semantic row twice

A runner can execute the intended workload and still produce invalid evidence by emitting one semantic observation twice. Duplicate rows can inflate coverage or make a strict comparison reject the entire artifact.

## What happened

The [July 28 oracle repair](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d/docs/tmp/2026-07-28-agent-workspace-rq3-oracle-accounting-repair.md) records preflight13 completing the workload but failing strict harness checks because the final Wrapfs semantic row was emitted twice. The contract required exactly 37 unique observations per mechanism and matching operation/outcome fields. After repair, modified-kernel preflight14 retained 37/37 paired checks, zero failing observations and a clean dmesg gate at `results/experiments/agent-workspace-rq3-preflight/20260728-rq3-full-preflight14/`. Preflight12 separately failed a slurped-jq expression; neither failed attempt was a mechanism-correctness result.

## Root cause

The report establishes duplicate final-row emission; it does not identify the precise extra emitter branch. Inference: counting observations without checking contract identity would overstate semantic coverage.

## Options and trade-offs

Deduplicating after collection can make a report readable but conceals a broken producer and possibly inconsistent observations. Correcting the emitter and requiring the expected unique contract rows costs little and preserves complete evidence. A generic signature or extra admission gate would not catch this specific reporting defect. Paired outcome records support bounded Linux comparisons; they establish neither stock source admission nor performance, and the retired Wrapfs/namei comparison is not today’s product architecture.

## Decision and rule location

The historical emitter and semantic contract were repaired. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own complete actual observations. This is fixed in the recorded scope.

## Notice it early

Compare total rows with unique operation identities and inspect the final observation. Keep duplicates as producer failures rather than silently accepting an inflated count.

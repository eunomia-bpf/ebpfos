# Several policy objects did not establish a need for programmable selection

Different program files and successful branch tests do not demonstrate that a programmable mechanism is necessary when a simpler table satisfies the same workload and budget.

## What happened

The 2026-06-15 [policy-diversity audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-policy-diversity-and-c8-blocker-audit.md) found several literal-name branches and an exact-table control passing the W1–W4 probes. The sampled real ccache compile also passed with the table, matching object hashes and direct_cache_hit=2. It retained this as negative evidence for the stronger C8 necessity claim. Raw `results/phase1/20260615T-parent-key-poc/table-budget.jsonl`; the report also names policy and table compile runs.

## Root cause

The tests distinguished program packaging and branch behavior, while failing to distinguish the proposed algorithm from its simpler competing implementation.

## Options and trade-offs

A table is cheap for a fixed mapping but may incur updates and stale-state costs; a program can compute dynamic decisions at dispatch and verifier cost. The deciding comparison must use the same actual workload and relevant budget, rather than a contrived table ceiling. Neither policy count nor this old workload proves present Linux compilation, stock closure admission or product speed.

## Decision and rule location

The namei_ext route was retired. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require evidence for the operation actually measured; these historical numbers do not establish present compiler performance.

## Notice it early

Ask whether the simpler control passes the same externally visible oracle. Count naturally exercised decision branches and real update/materialization costs before claiming necessity.

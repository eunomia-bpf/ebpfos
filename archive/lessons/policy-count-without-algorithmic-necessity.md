# Several policy objects did not establish a need for programmable selection

Different program files and successful branch tests do not demonstrate that a programmable mechanism is necessary when a simpler table satisfies the same workload and budget.

## What happened

The 2026-06-15 [policy-diversity audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-policy-diversity-and-c8-blocker-audit.md) found several literal-name branches and an exact-table control passing the W1–W4 probes. The sampled real ccache compile also passed with the table, matching object hashes and direct_cache_hit=2. It retained this as negative evidence for the stronger C8 necessity claim. Raw `results/phase1/20260615T-parent-key-poc/table-budget.jsonl`; the report also names policy and table compile runs.

The June 17 [cache transition run](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-17-w4-cache-transition-counterfactual.md) strengthened the negative control: the static table produced 40 wrong-local hits, but the updated exact table passed all 80 transitions with the same 160 update writes as the policy. The June 29 [mechanism update](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-29-c8-killer-experiment-update.md) then used 16-object epoch fixtures and a budget of ten. Per-object table/materialized/FUSE updates cost sixteen writes versus one preloaded policy epoch switch, but the reports explicitly withheld full workload credit. Even the trace-derived cache test used generated epoch payloads rather than live compile consumption: `results/phase1/20260629T-w4-ccache-bulk-cache-epoch-c8-release-v1/`. The June 30 [formal selection](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-formal-workload-selection.md) stopped making table insufficiency the research objective. A selected implementation’s write count and a configured threshold are observations, not a lower bound on all competing mechanisms.

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), environment/cache concern 2, returned to the same missing counterfactual: its plan supplied both implementations with externally computed cache-validity labels and required five state oracles, but no simultaneous different-epoch cgroup cell. The reviewer reasoned that a userspace validator plus symlink/rename selection could satisfy those global-state observations; this was a proposed alternative, not an executed five-state pass. Moving validation outside the hook can preserve a fair selection comparison, but cannot establish that BPF itself inspected content or that a program was necessary. Preloading generations and charging the full switch/update path is available to competing implementations too. Adding naturally required per-view observations can test a real scope distinction; adding a budget merely to defeat that control repeats the original circular argument.

## Root cause

The tests distinguished program packaging and branch behavior, while failing to distinguish the proposed algorithm from its simpler competing implementation.

## Options and trade-offs

A table is cheap for a fixed mapping but may incur updates and stale-state costs; a program can compute dynamic decisions at dispatch and verifier cost. The deciding comparison must use the same actual workload and relevant budget, rather than a contrived table ceiling. A competing daemon or indirection scheme could also preload generations and switch selection; that is an available design option inferred from the epoch contract, not a measured outcome in these reports. Fair comparison charges preparation, transition correctness and operations during updates, at extra experiment effort. Neither policy count nor this old workload proves present Linux compilation, stock closure admission or product speed.

## Decision and rule location

The namei_ext route was retired. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) require evidence for the operation actually measured; these historical numbers do not establish present compiler performance.

## Notice it early

Ask whether the simpler control passes the same externally visible oracle. Count naturally exercised decision branches and real update/materialization costs before claiming necessity.

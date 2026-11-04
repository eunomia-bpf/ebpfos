# Candidate trace hits were named as redirected-operation coverage

Counting substring matches for hand-selected names in a host trace does not measure how often an attached policy redirected the workload. The selected names, counting unit and execution subject must match the coverage claim.

## What happened

The [June 14 trace-witness report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-w1-trace-witness-manifest.md) records review corrections to a schema implying automatic trace-derived aliases and an operation_weighted_alias_hit_rate field. The actual inputs were four Redis and five nginx hand-selected candidates, with candidate substring hits divided by all strace file-operation lines. The renamed candidate_witness_hit_rate values were 0.004609526462666237 and 0.0031378162513058003. Neither policy nor KVM ran during manifest generation. Raw: `results/workloads/runs/20260614T-workloads-git-ceiling/`, each workload’s alias-manifest.json. The later [path oracle](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-w1-kvm-path-oracle-implementation.md) tested nine materialized entries in the modified kernel; it still did not establish full-build operation-weighted engagement.

The [June 15 attach-window design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-attach-window-optrace-design.md) and [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-attach-window-optrace-implementation.md) moved trace collection into the real ccache compile interval, yielding 40 cache-path file-operation lines and 16 lines matching four selected object names, ratio 0.4. Raw: `results/phase1/20260615T-w4-attach-window-optrace/`. This fixed the trace interval but retained a substring-name proxy, explicitly not a kernel decision counter or release operation-weighted hit rate. Changing where a metric is collected does not resolve what its numerator actually measures.

The August 1 [portal implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md) found two further false-engagement predicates: any FUSE opcode could pass, including delayed FORGET, and raw readdir dispatch counters could rise from /proc thread-resource snapshots before scope/name filtering. Repairs required measured file and directory FUSE requests, and visible_readdir only after the managed name, parent and application grant matched. The third real preflight then recorded 300 selections and 100 matched enumeration actions but failed separate all-thread accounting. The source names run 20260801T113049Z-3ee783a; it supplied no formal performance result. Scoped counters establish those operations rather than generic connection or dispatch activity.

## Root cause

The first labels conflated evidence that a name appeared with evidence of policy dispatch and a complete alias set. The review directly identifies these naming and denominator mistakes.

## Options and trade-offs

Keeping the candidate witness is cheap and useful for selecting real inputs. Parsing complete traces and observing actual redirected operations requires more collector and replay work, but supports workload coverage and overhead attribution. A synthetic per-entry KVM oracle tests path semantics at lower effort and remains narrower than a build. None supplies stock admission of compiled Linux; today’s Measurement/P4 obligations require the actual native and compiled subjects.

## Decision and rule location

The historical schema and rate were renamed and release credit withheld. [Design Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own claim scope and honest observations.

## Notice it early

Write down the numerator’s operation, denominator, sampling selection and whether the mechanism ran. A file name match or a populated map alone cannot establish workload engagement.

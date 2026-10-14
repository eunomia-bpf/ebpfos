# Bulk native unused-formal exports

| Rule/group | Size | Newly compiled | Newly admitted | Differential |
|---|---:|---:|---|---|
| Existing unused-formal projection | 56 interfaces /79 BusyBox roots; 2 exports /3 affected roots | 1 | WK pending | Existing family retained; no per-entry tests |

[Counts](native-unused-bulk-20261014.csv), [all interfaces/refusals](native-unused-bulk-20261014-interfaces.csv), [paired callers](native-unused-bulk-20261014-callers.csv).
Exports for `__sched_fork` and `perf_event_exit_event` clear their three native
ABI stops; only `perf_event_exit_task_context` newly compiles. `sched_fork` reaches
an unmaterialized `pick_task_fair` address in `fair_sched_class`; `perf_event_exec`
reaches `perf_event_stop` ABI. SC retains target sets; P native extern bindings;
V retains live ABI/type work.54 interfaces have no unused formals or >5 live registers.

Same three scoped source units and frozen9f631f46a plus formatted-prefix pass
compile0→1, no losses. Existing rule/contract checks are unchanged; the
[earlier family report](native-unused-followup-20261014.md) retains its differential.
All1,040 original functions/declarations and1,595 legacy BTF graphs agree.
One owned four-vCPU/1GiB KVM guest registers1,595 IDs/0; string loads0/−13 and
typed-store loads0/−22. No program or original native entry executes.

WK next `.build/p-native-unused-bulk-20261014/image`, checker215e4ffe8,
SHA256 `c481874c98abc3bd365fe9127c825ab6fd5abfba7b9a40f6f1226c5addda618b`; [definition](native-unused-bulk-20261014.def).
Raw `results/p-native-unused-bulk-20261014/` retains compressed complete export
census, compiler arms, BTF/audits and KVM triplets. Corrected reach readback lists
`__sched_fork` at2 paths; no separate perf-event helper rank exists. Initial
commentary175/177 counts were incorrect; the measured cohort is3 direct roots.
Canonical assets/archive members are borrowed; raw stays until report/CSVs push.

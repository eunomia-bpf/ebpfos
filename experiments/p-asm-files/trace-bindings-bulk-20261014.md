# Bulk tracepoint native bindings

| Group / rule | Size | Newly registered | Newly admitted eBPF | Check |
|---|---:|---:|---|---|
| Original static-call keys and BTF prototypes | 178 | 178 | WK pending | KVM1,778 IDs/register0; 1,600 prior prototype graphs unchanged |
| Stored binding declaration deferral | 7 BusyBox callers | 0 | WK pending | Compile3→3, no losses; 112 import /18 selector controls |

[Entries and call-contract previews](trace-bindings-bulk-20261014.csv),
[caller outcomes](trace-bindings-bulk-20261014-callers.csv),
[counts and identities](trace-bindings-bulk-20261014-summary.csv).
WK's125904Z leading binding affects184 overlapping paths; the historical
greedy_80 class contains178 tracepoint bindings (841 overlapping paths).
Retained IR identifies210 direct callers; only7 are BusyBox-executed roots,
with9 direct calls. No additional whole-image batch ran.

The first candidate lost3 compilations by importing trampoline addresses into
live tracepoint initializers. The generic deferral rule recovers all3:
`do_task_dead`, `run_timer_softirq`, `copy_page_range`. The other4 stops remain
unchanged. Registration leaves162 void-pointer extent and16 over-five-argument
call previews unresolved. Original Linux bodies and mutable keys remain;
SC keeps target sets and stored callable values, V keeps call ABI/pointer
contracts. No per-entry differential, new KOperation or verifier change.

WK handoff: `.build/p-trace-bindings-bulk-20261014/image`, imageSHA
`1a673131a445353f2de666662e90f5970b475288385fb250b829fd95f3652083`;
[compiler definition](trace-bindings-bulk-20261014.def), separate
[capture definition](trace-bindings-bulk-20261014-capture.def), and
`.build/p-trace-bindings-bulk-20261014/compiler/types.so` (7adc5a5f1 plus
only this deferral rule). Checker215e4ffe8. WK owns caller admission.

Raw: `results/p-trace-bindings-bulk-20261014/` (compressed selection,
key/prototype checks, compiler controls, initial/repaired scoped diagnostics,
image link and owned KVM registry-only boot). No eBPF program or Linux entry
was executed. Canonical assets were borrowed; no raw is deleted before this
analysis and its three CSVs are pushed.

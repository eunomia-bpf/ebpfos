# u-native-replay-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-native-replay-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u native replay removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`results/u-native-replay-removal-20261007/caller-context/commands.log`):

COMMAND clang -O1 -g -fPIC -emit-llvm -c /tmp/caller-context-fr3fq5xn/source.c -o /tmp/caller-context-fr3fq5xn/source.bc

Removal audit: 149 host tests, zero gain and no new KVM run. Earlier lane totals and 32/21,462 publication counts are historical reporting statements, not current WK execution or admission.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-native-replay-removal-20261007/summary.json` | `u_compiled` | 20 |
| `results/u-native-replay-removal-20261007/summary.json` | `u_admitted` | 20 |
| `results/u-native-replay-removal-20261007/host-plan.log` | `diagnostic` | COMPONENT_PLAN_HOST_PASS compiled exports, missing/ambiguous refusal, SCCs and type versions; KVM unmeasured |
| `results/u-native-replay-removal-20261007/host-runtime.log` | `diagnostic` | COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6 |
| `results/u-native-replay-removal-20261007/host-entrypoints.log` | `diagnostic` | caller: unsupported relocation in section syscall/ebpfos_dispatch_caller |
| `results/u-native-replay-removal-20261007/host-entrypoints.log` | `diagnostic` | COMPONENT_CLOSURE_ENTRYPOINTS_HOST_PASS entry_one_helpers=1 entry_two_helpers=2 shared_helper=1 unreachable_excluded=1 fail_closed=1 unused_imports_allowed=1 unresolved_import_rejected=1 |


[Key extract](u-native-replay-removal-20261007.tar.gz.key.csv): 168 rows, 25,140 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 21 regular members; 19 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained for the linked removal audit. Rereading the named `consumer` / `removed_producer` header recovers 13 pairs: this is an ordinary tab-separated file whose declared header the initial reader did not recognize. The CSV adds named cells with original line numbers; earlier positional records remain. These references describe retired routes and authorize no restoration.


# m2-wait-callers-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-wait-callers-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 wait callers 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [WAIT-CALLERS.md](../../../experiments/m2-busybox-set/WAIT-CALLERS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Historical declared-wait caller review: 275 direct witnesses were checked. Host reread preserves both suites: 13 tests in 7.493s failed once (`13 != 12`); later 19 tests in 14.736s ended `OK`. The key extract still has its original cap limitation. These are syntactic/host diagnostics, not a restart or drain-completeness proof.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `direct-tests.log` | Host tests / failure count | 13 / 1 |
| `tests.log` | Later host tests / summary | 19 / OK |
| `m2-wait-callers-20261007/summary.json` | `without_selected_calls_but_local_unknowns.account_pipe_buffers.indirect_sites` | 0 |
| `m2-wait-callers-20261007/summary.json` | `without_selected_calls_but_local_unknowns.account_pipe_buffers.assembly_sites` | 1 |
| `m2-wait-callers-20261007/tests.log` | `diagnostic` | test_nested_caller_retains_own_state_and_future_result (test_wait_liveness.CallerLivenessTests.test_nested_caller_retains_own_state_and_future_result) ... ok |
| `m2-wait-callers-20261007/tests.log` | `diagnostic` | test_pass_does_not_change_ir (test_wait_liveness.CallerLivenessTests.test_pass_does_not_change_ir) ... ok |
| `m2-wait-callers-20261007/tests.log` | `diagnostic` | test_invoke_preserves_old_value_not_result (test_wait_liveness.LivenessTests.test_invoke_preserves_old_value_not_result) ... ok |
| `m2-wait-callers-20261007/tests.log` | `diagnostic` | test_result_is_not_available_before_wait (test_wait_liveness.LivenessTests.test_result_is_not_available_before_wait) ... ok |


[Key extract](m2-wait-callers-20261007.tar.gz.key.csv): 8,531 rows, 900,095 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 32 regular members; 25 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 1 extraction limitations. Key extract exceeded 900,000 bytes; raw retained. Full limitation fields are in the CSV.


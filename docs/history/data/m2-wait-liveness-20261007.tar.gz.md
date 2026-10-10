# m2-wait-liveness-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-wait-liveness-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 wait liveness 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [WAIT-CONTINUATIONS.md](../../../experiments/m2-busybox-set/WAIT-CONTINUATIONS.md).

Recorded invocation/tool observation (`m2-wait-liveness-20261007/first-attempt-opt.log`):

0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/m2-idiom-census/wait-liveness.so -passes=ebpfos-wait-liveness /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc -disable-output

Recorded analysis scope: Syntactic SSA liveness at selected declared scheduling calls. Not source-memory liveness, a continuation ABI, context/sleep permission, restart certification, drain completeness or stock admission. No new execution or admission is claimed.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-wait-liveness-20261007/tests.log` | `diagnostic` | test_invoke_preserves_old_value_not_result (test_wait_liveness.LivenessTests.test_invoke_preserves_old_value_not_result) ... ok |
| `m2-wait-liveness-20261007/tests.log` | `diagnostic` | test_result_is_not_available_before_wait (test_wait_liveness.LivenessTests.test_result_is_not_available_before_wait) ... ok |
| `m2-wait-liveness-20261007/summary.log` | `diagnostic` | "timeout": 64 |
| `m2-wait-liveness-20261007/summary.log` | `diagnostic` | "sites_with_live_result": 52, |
| `m2-wait-liveness-20261007/first-attempt-opt.log` | `diagnostic` | opt-18: /usr/lib/llvm-18/include/llvm/Support/Casting.h:662: decltype(auto) llvm::dyn_cast(From *) \[To = llvm::Argument, From = const llvm::Value]: Assertion `detail::isPresent(Val) && "dyn_cast on a non-existent value" |
| `m2-wait-liveness-20261007/first-attempt-opt.log` | `diagnostic` | 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/m2-idiom-census/wait-liveness.so -passes=ebpfos-wait-liveness /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc -disable-output |


[Key extract](m2-wait-liveness-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 23 regular members; 17 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained as an archive input opened by [wait_callers.py](../../../experiments/m2-busybox-set/wait_callers.py), [wait_liveness.py](../../../experiments/m2-busybox-set/wait_liveness.py).

# Callback field copies

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ LLVM analysis now records nominal callback-field copy dependencies
and solves their initializer/store values to a fixed point. In the saved
canonical IR/BTF it records **66 copy edges** across 1,557 discovered fields
(previously 1,541). The additional fields include typed loads used as copy
sources, even when those fields are not themselves called.

It recovers **60 additional stored-target edges** in three fields:

| Source field | Previous known targets | After source-copy analysis |
| --- | ---: | ---: |
| `ftrace_ops.saved_func` | 9 | 12 |
| `perf_buffer.free_aux` | 1 | 2 |
| `pr_cont_work_struct.func` | 40 | 96 |

Targets come from initializers and stores, including values copied from
another nominal field; sharing a function prototype creates no dependency.
Reports identify a field by BTF record/member IDs, since displayed type names
can repeat. Correcting unresolved-index attribution also removes 29 formerly
recorded field-target edges: an uncertain address is retained as an unresolved
memory effect, rather than assigned to field zero. Prototype checks
remain separate from target-set completeness and body availability.

All canonical field sets remain open: erased destinations, memory copies,
opaque code effects and incomplete registrations remain obligations. There
are still 23 closed call sites, 21 lowered calls, 14 encoded private callback
parameters and 3,447 remaining indirect sites. Source-copy discovery supplies
no configured-image admission evidence.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/sc-field-effects-20261007/`.

[Full technical record and rounds](../../history/2026-10-10-sc-static-calls-rounds.md#field-effects).

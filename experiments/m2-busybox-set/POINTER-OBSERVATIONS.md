# Pointer observations and layout-migration contracts

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Canonical `20261006-2d3e88d9f`, original LLVM18.1.3 IR. Read-only C++ LLVM pass; no compiler lowering, admission or switching execution.

**10,821/20,965 IR definitions contain explicit pointer-observation/address-encoding records; 710 occur among the 1,012 traced BusyBox functions.** Counts below overlap across classes; they are potential semantic obligations, not verified blockers or inferred migration failures.

Excluding bodies with only syntactic NULL comparisons leaves 5,858 functions (437 traced) with other observations or constant address origins. This exclusion does not establish that a runtime operand is non-NULL.

| IR observation | Sites | Functions | Traced functions |
| --- | ---: | ---: | ---: |
| `encoded_arithmetic` | 9,639 | 2,665 | 191 |
| `encoded_assembly_argument` | 190 | 127 | 11 |
| `encoded_call_argument` | 953 | 656 | 40 |
| `encoded_comparison` | 2,458 | 1,106 | 79 |
| `encoded_control` | 180 | 107 | 7 |
| `encoded_reconstruction` | 3,450 | 1,785 | 143 |
| `encoded_return` | 480 | 480 | 35 |
| `encoded_store` | 1,344 | 645 | 38 |
| `pointer_equality` | 5,776 | 2,637 | 255 |
| `pointer_null_comparison` | 21,560 | 8,482 | 548 |
| `pointer_order` | 3,186 | 1,517 | 94 |
| `pointer_to_integer` | 6,340 | 2,686 | 201 |

Joined by containing-function name to the recorded construction/lifecycle plus assembly dependency envelopes. Counts include shared core bodies and overlap across columns. They neither attribute an observation to a changed type nor complete an unresolved closure.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-pointer-observations-20261007.tar.gz (record)](../../archive/history/data/m2-pointer-observations-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#pointer-observations).

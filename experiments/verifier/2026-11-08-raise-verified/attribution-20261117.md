# Refusal ledger, census `raw/verified-census-20261117T122029Z` batches 000-009

20,135 rows: `verified` 12,945, `rejected` 6,040, `budget_exceeded` 622,
`incomplete` 526, `load_infrastructure` 2. Every row carries one family.
`verified` counts include the 11:07 re-lower, whose rebuilt units also changed
compiler state, so only the rows of a cohort whose *retained* diagnostic is
the family text are attributable to a fix.

| Rows | Family | Fix | In a base |
|---:|---|---|---|
| 241 | `math between percpu_untrusted_ptr_or_null_ pointer` (unbounded min) | 4: `PTR_UNTRUSTED` offset early return | no |
| 432 | `percpu` argument/result type mismatch | 5 covers the 324 nullable + 45 untyped-mem; 7 covers the 42 that are both nullable and unchecked. 21 remain `scalar`: the source pointer itself was lowered to a raw word | no |
| 728 | `invalid mem access 'scalar'` | 2 covers the **337** whose retained log carries the option-A line; the other 391 do not (322 const-base, 106 helper, 65 const, 33 half-word, overlapping) | no |
| 310 | `program of this type cannot use helper bpf_unspec#0` | compiler: `asm goto` + ALTERNATIVE_TERNARY at `cpufeature.h:101` lowers to `call unknown#0` | no |
| 227 | option-B `mem_or_null` | 6: `PTR_TO_MEM` accepted by `use_source_invariant` | no |
| 175 | `same insn cannot be used with different pointers` | none: source assigns two different pointer types on the two arms of a branch | — |
| 139 | `invalid mem access 'ptr_or_null_'` | none: 46 container-of (list member keeps `list_head` type), rest merge keeps `PTR_MAYBE_NULL` | — |
| 110 | `invalid mem access 'untrusted_ptr_or_null_'` | compiler: 75 rows carry a `file:0` coordinate the `line<<10|col` match cannot equal | no |
| 622 | `load CPU budget exceeded: 60 seconds` | none: budget; replay measures the recovery | — |
| 418 | `load worker ended (signal 9)` | none: the 4 GiB guest limit, not a CPU budget | — |

The `other` rows (below 100 each) are dominated by 99 `off=1 size=1` bound
mismatches and 94 non-sleepable `_copy_from` calls.

## What the ledger is for

After 922 installs the five-fix image, a census re-reads these same families.
The five fix cohorts (241 + 432 + 548 + 227 + left-shift's real share) are
what a fix can move; the budget and worker families move only with a queue
setting; the four compiler families need lowering work and will not move.

## Second fix in this pass

`percpu_btf_ptr_types` listed `PTR_MAYBE_NULL` and `PTR_UNTRUSTED` as
separate combinations; a per-cpu field loaded without a check *and* without
a null test matched neither (kernel `ebf063aad`, parent `cce7b8bbc6`).

# 804 rows load through a may-be-null pointer with no null test

Census 917, full-log classification. A load whose base register's printed
type carries `_or_null_` and whose source has no null test:

```
; bus.c:88
87: (07) r1 += 16          ; R1=untrusted_ptr_or_null_list_head(id=108)
88: (79) r9 = *(u64 *)(r1 +0)
R1 invalid mem access 'untrusted_ptr_or_null_'
```

```
; set_blocksize
12: (79) r2 = *(u64 *)(r1 +16)   ; R2=untrusted_ptr_or_null_address_space(id=5)
13: (79) r7 = *(u64 *)(r2 +0)
R2 invalid mem access 'untrusted_ptr_or_null_'
```

**804 loads**, split by the refusing register:

| Register kind | Rows |
|---|---:|
| `untrusted_ptr_or_null_<t>` | 504 |
| `*_mem` with `_or_null_` | 448 |
| `trusted_ptr_or_null_<t>` | 300 |
| `rdonly_untrusted_mem` may-be-null | 44 |

## Where the refusal comes from

Two distinct sites, both explicit `type_may_be_null` tests before the access:

- `PTR_TO_MEM` may-be-null: `check_mem_access`, verifier.c:9998, prints
  `R%d invalid mem access '<type>'` and returns `-EACCES` before
  `check_mem_region_access`.
- `PTR_TO_BTF_ID` may-be-null: the `PTR_TO_BTF_ID` branch at :10163 requires
  `!type_may_be_null(reg->type)`, so such a pointer falls through to the
  final else, which prints the same message at :10178.

So the family is one rule stated twice: a nullable pointer may not be
dereferenced directly; the source must test it.

## Why the fix is not a verifier relaxation yet

The refusal is about the *program's* invariant, not the load's safety: a
`List_empty`-guarded walk dereferences a pointer the source proved non-NULL
on the taken path, but the compiler recorded the walk before that proof, or
the lowering dropped the test. Two candidate repairs, in order of cost:

1. **Lowering**: keep the source's null test (the `w2 == 0` branch at the
   site exists in the log for several of these), so the register is no
   longer `_or_null_` at the load. No verifier rule changes.
2. **Verifier**: admit a may-be-null pointer when the source's own invariant
   coordinate says the walk is inside a proven-non-null scope, the way
   `use_source_invariant` already admits a mem access (fix 6).

Neither is implemented. Recorded so the family is counted where it belongs
once my two tree fixes stop masking it: batch-000 of the 20:06Z census shows
`R0 invalid mem access 'ptr_or_null_'` at 49 rows against 4 in 917, i.e. the
loads now reach this refusal instead of stopping earlier.

## First measured signal (census 934, batch-000 only)

| Outcome | 917 | 934 |
|---|---:|---:|
| verified | 1,325 | **1,357** |
| `invalid mem access 'ptr_or_null_'` | 4 | **49** |
| `load worker ended (signal 9)` | 39 | 79 |
| `load CPU budget exceeded` | 59 | 38 |

One batch of 17; the full comparison follows the census.

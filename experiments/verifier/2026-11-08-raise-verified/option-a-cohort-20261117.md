# Fix 2's real cohort: 663 loads, measured from full verifier logs

Census 917 retains every load's complete verifier log in
`guests/batch-*/run-output.tar.gz` -> `objects/loads.csv` (31,693 load rows,
`rejection` holds the whole log). Counting from that log instead of the
106-character `first_diagnostic` in `entries.csv` is what this record replaces:
the earlier 337 was a text-prefix count that missed loads whose log carries
the option-A line but whose row's first diagnostic is something else.

## Measured, 17 batches

| Load ends at | Loads | of which logged `relies on verifier option A` |
|---|---:|---:|
| verified | 19,765 | - |
| `invalid mem access 'scalar'` | 721 | **663** |
| `invalid mem access 'untrusted_ptr_or_null_'` | 328 | 175 |
| `expected=percpu_ptr_` | 751 | - |
| `unbounded min` (all shapes) | 979 | - |
| `invalid mem access 'mem_or_null'` | 341 | 93 |
| `cannot use helper bpf_unspec#0` | 326 | - |
| `sleepable ... _copy_from_user` | 272 | - |
| other | 5,590 | - |

2,512 loads log an option-A admission at all, in any outcome.

## What it means for fix 2

**663 loads reach `invalid mem access 'scalar'` after an option-A admission**
- the exact shape fix 2 was written for (an address word read outside every
field view, then dereferenced). The other 58 `scalar` refusals have no
option-A line and keep their own reason.

A further 175 option-A loads die at `invalid mem access 'untrusted_ptr_or_null_'`
and 93 at `invalid mem access 'mem_or_null'`, which fix 4 and fix 6 address;
they are not counted in fix 2's cohort.

So 663 is the number the post-922 census tests for fix 2, and 1,169 option-A
loads fail for some later reason (a different diagnostic entirely).

## Why this way of counting is the one to keep

`entries.csv` keeps one truncated line per load; `loads.csv` keeps the whole
log. Every family number in this directory should come from `loads.csv` where
it exists, and say so. The 337 figure in `unbounded-min-20261117.md` and the
740 figure in `census-917-final-20261117.md` are both `entries.csv`
prefix counts and are superseded for fix 2 by the 663 above.

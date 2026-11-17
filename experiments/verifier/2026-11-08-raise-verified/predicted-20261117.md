# Families already covered in tree, not yet in the image

Census `raw/verified-census-20261117T122029Z` batches 000-015, 15 of 17:
29,672 retained entries - **18,583 verified, 9,344 rejected, 957 budget,
786 incomplete, 2 load_infrastructure**. The base it ran on carries fix 1
only; fixes 2-8 sit in the tree and reach a guest at job 922.

So every family below is a *prediction*, and the census after 922 is what
tests it. Each is counted by its retained text, one row per program.

| Retained text (prefix) | Rows | Tree fix | Why it should move |
|---|---:|---|---|
| `R1 type=percpu_ptr_or_null_ expected=percpu_ptr_, percpu_rcu_ptr_, ...` | 556 | 5, 7 | `percpu_btf_ptr_types` now lists `PTR_TO_BTF_ID\|MEM_PERCPU\|PTR_MAYBE_NULL` and its `...\|PTR_UNTRUSTED` form; `bpf_this_cpu_ptr` keeps `PTR_MAYBE_NULL` on the result when the argument had it |
| `R1 type=percpu_untrusted_ptr_or_null_ expected=...` | 94 | 7 | same table, `...\|PTR_UNTRUSTED` entry added by fix 7 |
| `R1 type=rdonly_percpu_untrusted_mem` | 59 | 7 | `PTR_TO_MEM\|MEM_PERCPU\|PTR_UNTRUSTED` (+`MEM_RDONLY`) entries |
| `math between percpu_untrusted_ptr_or_null_ pointer and register with unbounded min` | 386 | 4, 7 | fix 4's `PTR_UNTRUSTED` early return; fix 7 supplies the type |
| `math between untrusted_ptr[_or_null]_ pointer ... unbounded min` | 221 | 4 | fix 4 |
| `math between trusted_ptr_ pointer ... unbounded min` | 116 | none | open: trusted half, needs an object bound (see `unbounded-min-20261117.md`) |
| `math between mem_or_null pointer ... unbounded min` | 72 | none | open |
| `invalid mem access 'scalar'` | 394 + 169 + 108 | 2 | option-A `outside_field_view` |
| `invalid mem access 'mem_or_null'` | 227 | 6 | option B over `PTR_TO_MEM` |
| `program of this type cannot use helper bpf_unspec#0` | 379 | none | lowering: `ALTERNATIVE`'s `asm goto` block (see `unspec-call-20261117.md`) |
| `same insn cannot be used with different pointers` | 253 | 8 | diagnostic only, moves nothing |
| `program must be sleepable to call sleepable kfunc _copy_from_user` | 150 | none | open, new family |

The table is the test plan for the next Native image. Two rows name no fix:
116 trusted `+=` rows and the 379-row `asm goto` lowering gap.

## Added after this census (in `main`, first image at job 929)

| Row | Source fix | Measured cohort |
|---|---|---:|
| `The sequence of 1048577 jumps is too complex` | `BPF_COMPONENT_LIMIT_JMP_SEQ` 1<<20 -> 1<<22, kernel `8be76251b` | 111 |
| `R<n> min value is outside of the allowed memory range` with `mem(sz=0)` | `check_mem_region_access` skips the range tests when no size is tracked, kernel `6f62d6e8f` | 150 |

Both are measured from full verifier logs (`option-a-cohort-20261117.md` has
the method). The 929 image carries the jump-depth fix and the mem-size fix
together, so one census tests both.

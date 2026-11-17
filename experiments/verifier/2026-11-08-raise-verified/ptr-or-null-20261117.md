# The `ptr_or_null_` refusals (139 rows)

Census `raw/verified-census-20261117T122029Z`, batches 000-009.

| Split | Rows |
|---|---:|
| log prints an option-B line | 63 |
| no option-B line | 76 |
| of all 139, `p += -<offset>` just before the failing read (container-of shape) | 46 |

Two mechanisms, neither a missing verifier relaxation.

**Container-of through a list member.** `chroot_fs_refs` (`fs_struct.c:62`)
walks `for_each_process_thread`; the lowering turns the container macro into
`r3 = *(u64 *)(r2 + 904)` (`ptr_or_null_list_head`), `r1 = r3 - 904`,
`if r1 != r2 goto`. The pointer keeps the `list_head` BTF type through the
subtraction, so the later `*(u64 *)(r3 + 736)` is bounds-checked against
`struct list_head`, not the containing `task_struct`, and the reachable
`fs` field lies outside it. Native computed the same address without a type;
the verifier needs the container type, which only the lowering knows.

**Null check swallowed at a merge.** The failing instruction sits at a join
(`10: if ... goto pc+4` -> `18: goto pc+6` -> `25:`), and the state arriving
from the false arm still carries `PTR_MAYBE_NULL`. Whether that is a merge
defect or the source's own path needs the two predecessor states side by
side, which the log for these 139 rows does not print.

Both are recorded as compiler/merge work, not as candidates for a rule
relaxation.

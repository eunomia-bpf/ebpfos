| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply landed scalar-alias rule b927f8734 to the new WK loss | Restored 1; control lost 0; new links 0 | Exact saved two inputs, only arg-packets.so changes, same KVM image; existing six 4,096-pair family windows reused |

Raw: `results/p-extfrag-regression-20261019/`. [Outcomes](outcomes.csv): __bpf_trace_mm_page_alloc_extfrag reproduces the scalar rejection before and passes complete-load verification after; sched_process_fork remains admitted. All [eleven current P/V losses](current-regressions.csv) have matching-hash recovery evidence: ten reuse pushed receipts, one is replayed here. [Counts](counts.csv), [identities](identities.csv). No new whole-image batch, live link or callback execution is claimed. The [reused family differential](family-kvm.csv) compares original/lowered native-backend userspace ABI/state in KVM; this callback's individual equivalence remains unmeasured.

After 4732ee970 pushed, [archive verification](retained-archive.csv) checked every raw/build member before [retirement](retirement.csv); no canonical inputs were copied. The compressed replay archive retains both real KVM arms.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply landed scalar-alias rule b927f8734 to the new WK loss | Restored 1; control lost 0; new links 0 | Exact saved two inputs, only arg-packets.so changes, same KVM image; existing six 4,096-pair family windows reused |

Raw: `results/p-cap-regression-20261019/`. [Outcomes](outcomes.csv): __bpf_trace_cap_capable reproduces the scalar rejection before and passes complete-load verification after; sched_process_fork remains admitted. All [thirteen current P/V losses](current-regressions.csv) have matching-hash recovery evidence: twelve reuse pushed receipts, one is replayed here. [Counts](counts.csv), [identities](identities.csv). No new whole-image batch, live link or callback execution is claimed. The [reused family differential](family-kvm.csv) compares original/lowered native-backend userspace ABI/state in KVM; this callback's individual equivalence remains unmeasured.

After 71646375e analysis/CSV push, retired 199 completed raw/build paths and 4096000 allocated path bytes;no active readers or retained raw archive. Canonical inputs untouched;two P roots remain below3GB. [Retirement](retirement.csv).

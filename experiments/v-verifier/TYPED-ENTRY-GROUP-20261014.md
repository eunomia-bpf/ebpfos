# Typed inputs for compiled globals

| Rule / WK group | Group size | Newly admitted | Differential |
|---|---:|---:|---|
| Match emitted typed argument contracts to stock task/VMA producers / map-value entry mismatches | 96 | **4 bodies / 4 full loads**, baseline **0→4** | **4,096** same-task records match native Linux; NULL/scalar callers reject load-only |

[CSV](TYPED-ENTRY-GROUP-20261014.csv) cites `results/v-typed-entry-group-20261014/`: final paired receipts `kvm/2.tar.gz`, control receipts `negative/kvm/1.tar.gz`, complete preparation/control evidence `checks.tar.gz`, and paired `differential/seeded-{native,bpf}-execution.txt.gz`. Every unit comes from WK125904's saved compilation cache; all 96 root bodies/callees compare unchanged after entry generation, with the exact original field-authority table. Image `c64c4b98d385`, checker `215e4ffe8`, four CPUs/4 GiB and budgets remain unchanged. No new compiler lowering, full-image preparation, native export, kernel change or KOperation.

The shared caller already handles enclosing members. It now handles plain typed formals with explicit trusted/untrusted contracts and complete matching task/VMA layouts, using stock helper158 or helper180's live callback. Eighteen entries get producers. Seven host controls refuse missing/conflicting contracts and wrong/incomplete layouts. The initial full-pointer lookup matched none; complete pointee layout matching preserves the check and repairs selection.

New bodies: `ptrace_may_access`, `signal_wake_up_state`, `task_fork_fair`, `futex_cleanup`. Eight bodies now reach field-authority/nullable-pointer failures; 84 remain unchecked, including unavailable bindings and unsupported input producers. **Three regression entries remain unchecked; `find_mergeable_anon_vma` still needs a checked pointer-bearing stack-record ABI. Four older regressions remain unresolved.** WK containing acceptance is pending.

The differential executes the actual generated caller and original `ptrace_may_access` body at READ_FSCREDS, against native Linux's same-task proc-fd readlink oracle. This is bounded same-task coverage, not original Linux caller closure or BusyBox replacement execution. Two libbpf section notices remain in raw; all 4,096 complete case records and completion markers agree. The first post-load private-map update failed before calls; the final run initializes the actual four-byte input before loading, preserving ownership checks. Both failed attempts remain compressed. Invalid controls are never executed.

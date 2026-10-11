# Register results from pointer/count progress

[Counts](register-progress-20261011.csv), [assembly bodies](register-progress-20261011.assembly.csv),
[scoped compiler/load verdicts](register-progress-20261011.scoped.csv) and
[paired observations](register-progress-20261011.cases.csv) cite
`results/p-register-progress-20261011/`, compressed as
`results/p-register-progress-20261011.tar.gz`. LLVM 18.1.3; canonical stock
admission/native Linux 7.1.8 #10; execution/scoped-load Linux 7.1.8 #2,
the retained locked-XOR image. Configuration and verifier limits unchanged.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Prove pointer + remaining = entry pointer + entry count over matched SSA edges; return the count and rebuild the pointer with a typed GEP. A narrowed tail needs both upper-bit and non-underflow proofs. | **0 originals admitted; 1 auxiliary newly compiled:** `rep_stos_alternative`, aggregate-return failure → **169 instructions** in WK's saved pipeline. Its actual KVM load stops before checking the body at an unknown-size pointer prototype. WK admission pending. | **1,024/1,024 separate native/eBPF KVM matches**, canonical stock family admission; nine progress controls and six related host methods pass. |

The family checks wide loops, bounded 32-bit tails, explicit early exits,
remaining count, pointer progress, stop counter and whole-buffer hash. No
fault is provoked. The compiler retains the helper's actual narrow operations,
fault operations and recovery edges; unknown relations retain their results.
Initial setup failures and a stale NOP exception-table negative control
(also failing with the previous compiler) remain beside the corrected controls.
The failed CSV publication check and original files are retained; LF records
and quoted fields preserve every parsed value, including diagnostic spaces.

All **120** real extents run together: **35 lifted / 47 aliases / 38 unavailable**,
five caller variants, no lost definitions. `rep_movs_alternative` retains its
aggregate requirement. WK `081925Z` has no compiler losses; the two requested
string/printk hubs already compile, while `copy_from_kernel_nofault` still
needs its incoming recovery register. No full-image batch was run here.
WK can rebuild the committed rule; the overlay/tools remain in
`.build/p-register-progress-20261011/`.

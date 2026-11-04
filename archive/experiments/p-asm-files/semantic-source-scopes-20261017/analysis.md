# Resolved source-scope semantics

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Include resolved enum values,expression types and record offsets in source-scope equivalence | 0 originals;28 scheduler source bodies retained | KVM C semantic control:original252,old214,fixed252;2 wrong substitutions→0 |
| Retain composed RCU/reference contracts | 0 new;9 scheduler entries linked in place together,0 lost | 12,288 kernel PID/reference comparisons,0 differences;7 invalid graphs refuse;BusyBox/hotplug/workers,two generations and rollback,0 errors |

Repair5014819a08b0:identical expanded function tokens can resolve differently through enum,record and typedef declarations in another header. The compiler now includes resolved constant values,canonical expression types and their size/alignment,member offsets and bitfield widths in its existing substitution restriction. Unavailable runtime expression semantics defer. Static assertions carry no runtime operation;their Clang diagnostic strings may lack types,and builtin-function placeholders have no object layout. Failed/final preparations are retained.57 host controls pass;all4 affected scheduler translation units preserve the same28 source bodies and28 lock/36 unlock sites. This is preparation,not28 admissions. Regenerate source inventories with the frontend;older digests cannot authorize the new substitution.

The C semantic control executes in user space inside KVM;the separate source-compiled eBPF family uses real kernel RCU,lookup,acquire and native release. Its1,248 executable bytes match the previous checked family exactly. The scheduler check reuses the existing9-entry object and unchanged native image;individual body hits and per-call cost remain unmeasured. No kernel/verifier/budget/registration change,whole-image batch or new timing study. The inherited2,048-subprogram cap differs from upstream256. Mixed task/hardirq/NMI locking and mutable ops/shared-state compatibility remain open;print_dl_rq remains withheld.

Raw:`results/p-semantic-source-scopes-20261017/`,including compressed commands,failed/final source preparations,replay archive,and `kvm/semantic-scopes-*` serial/output plus verdicts. Adjacent CSVs retain the key data and exact input identities. LLVM18.1.3;KVM Linux7.1.8 L1.

After `34a73f228a96` and its analysis/CSVs were pushed,removed 75988992 allocated bytes of own source/guest scratch and raw. Exact small guest inputs,compiler/source replay and scope metadata remain compressed under the single P build root;all41 live thin members remain. [Retirement](retirement.csv).

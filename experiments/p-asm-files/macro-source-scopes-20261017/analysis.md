# Native boundary preemption scopes

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain exact macro scopes through existing stock kfuncs | 0 originals;33 originals+1 helper converted in scheduler source | KVM:12,288 native PID/reference comparisons,0 differences;11 invalid graphs reject |
| Existing scheduler object | 9 linked in place together;0 new,0 lost in this retained set | BusyBox,hotplug,workers,two generations and rollback;0 errors;individual hits unmeasured |

One generic importer discovers preemption disable/enable alongside RCU lock/unlock. It checks configured expansions and dependencies,retains the original body when substitution is unavailable,and leaves stock verification unchanged. All4 scheduler TUs now retain37 disable/19 enable calls and the existing28 RCU lock/36 unlock calls. This is source preparation;original-body admission and cross-call context transfer remain unmeasured.

The old compiler admits an unmatched-disable control,which was never executed. The new path refuses it,unmatched/nested preemption and sleeping inside a held scope. Other before cases stop at native-thunk relocation.70 host controls pass;JIT decoding finds22 direct E8 boundary calls,including8 preemption calls,with no synthetic wrapper layer. Native image/registrations and verifier budgets stay unchanged;the inherited subprogram cap is2048 versus upstream256. No new timing study or whole-image batch. Hardirq/NMI,lock order and mutable-ops acceptance remain open;print_dl_rq stays withheld.

Raw:`results/p-macro-source-scopes-20261017/`,including compressed failed/final preparations and3 KVM attempts;final receipts are in `kvm/macro-scopes-final/`. Initial declaration and GS-counter failures are diagnostics. Adjacent CSVs retain key data and identities. LLVM18.1.3/KVM Linux7.1.8 L1.

After `36b2c7fce1da` and its analysis/CSVs were pushed,removed 93069312 allocated bytes of own source/guest scratch and raw. Exact small guest inputs,compiler/source replay and scope metadata remain compressed under the single P build root;all41 live thin members remain. [Retirement](retirement.csv).

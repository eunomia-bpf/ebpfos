# RCU boundary composition

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Derive RCU entry duties per source call site, not from the mere presence of a local scope | 0 originals; 6 missed host-family duties restored | 31 host controls; nested/all-predecessor scopes retain; opaque calls forget protection |
| Carry scopes, borrowed pointers and acquired references across actual BPF subprogram calls | 0 originals; 9 existing scheduler entries retained together | KVM: 24,576 native PID/reference comparisons, 0 differences; 14 invalid graphs refuse |

Only exact configured stock scope definitions establish local protection. The source CFG takes the minimum depth across predecessors; opaque calls and assembly discard that fact. Old or unmatched inventories cannot erase an entry duty. Registration still uses ordinary KF_RCU_PROTECTED; no pointer kinds, native ABI, kernel verifier semantics or budgets change. Four scheduler source objects remain byte-identical. The 821-body native scheduler cut has the same contract output; five existing sleepability candidates remain unapplied, not claimed fixed. The actual find_get_task_by_vpid lookup retains its local protection.

The first KVM attempt exposed an overstrict test expectation: stock verification permits an untrusted, fault-tolerant probe read after unlock. Those two programs were never executed. The final family separately admits those load-only probes and rejects reference acquisition from expired pointers, including unlock/relock across subprograms. A second preparation stopped on an unavailable optional translated-code dump; it ran no comparisons. The completed attempt executes six valid graphs, including cross-call borrow, transfer and nesting. Nine retained scheduler entries switch together under BusyBox/hotplug/workers/two generations/rollback, errors 0; individual hits and new original-body admissions remain unmeasured.

This closes a source inference shortcut and adds cross-call evidence, not the full mixed task/hardirq/NMI locking PoC or mutable-ops PoC. print_dl_rq remains withheld. No whole-image batch or timing study; inherited L1 subprogram cap 2048 versus upstream 256. LLVM 18.1.3, KVM Linux 7.1.8 L1. Raw: `results/p-rcu-call-composition-20261017/`, completed receipts `kvm/rcu-call-composed/`; adjacent CSVs retain small key data and identities.

After `f92451569514` and its analysis/CSVs were pushed, retired 125231104 allocated regular-file bytes of owned raw/scratch;compressed replay (including the complete local tool include closure),one P build root and all41 active thin members remain. [Removal manifest](retirement.csv).

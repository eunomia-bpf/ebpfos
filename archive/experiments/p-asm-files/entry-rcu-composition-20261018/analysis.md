| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Compose native-entry RCU duties from verified caller scopes | **0 originals; whole-image gain 0**; 2 cold shapes recovered, 0 lost | 49,152 KVM native PID/input pairs,0 differences |

Every verifier visit must supply an explicit stock RCU/spinlock scope to discharge a global callee’s duty. Unprotected direct calls and all address edges propagate duties;unseen,mixed and callback paths remain conservative. No verifier answer,state,budget,instruction or registration changes. Two bookkeeping bits fit existing padding; old layouts match.

[20 paired cold controls](cold-controls.csv),[375,000 host graph-path comparisons](counts.csv),[differential](differential.csv) and[8 positive/14 negative lifetime/context verdicts per image](lifetime-controls.csv) pass. All 74 observed JIT function sizes match ([sizes](jit-sizes.csv)). **Scheduler linked in place 12 together**,retained through BusyBox/hotplug/two generations/normal rollback,one journal, errors 0;individual hits unmeasured ([count](linked.csv),[journal](scheduler-journal.csv)). All 8,739 native interfaces / 195 requirements retain ([contracts](image-contracts.csv)).

**PoC 2 remains unaccepted:**actual native caller-held RQ locks,IRQ/RCU guarantees and per-CPU lifetimes remain unproved. All 827 saved scheduler rows were re-read: 12 terminal-RCU stops are covered by the preceding rule, one per-CPU bound remains,and the old 3 native-RCU stops are superseded ([stops](scheduler-context-stops.csv),[old causes](superseded-stops.csv)). Return to current boundary ABI stops;no whole-image batch or timing study.

Raw:`results/p-entry-rcu-composition-20261018/`. Credited runs:`control-kvm/{before-final,after-current}/`,`family-kvm/before/`,`retained-kvm/current/`. [Identities](identities.csv),[uncredited failures](diagnostics.csv). Matched frozen owning TUs plus this patch,not a full current-checkout rebuild;LLVM18/BPFv4,L1 Linux7.1.8,inherited2048 subprogram cap,not upstream-stock admission. Removed 338,956,288 allocated bytes of a pushed superseded image;canonical inputs borrowed ([retirement](retired.csv)).

After evidence push `5665c39b8`,hash-checked both archives and retired 981 owned files/457 symlinks / 1,077,874,688 allocated bytes;all 41 thin members and the current image remain. [Archives](archives.csv),[cleanup](cleanup.csv).

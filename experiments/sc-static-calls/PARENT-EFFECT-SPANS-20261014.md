# SC native-parent write spans

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Complete native parents at erased origins; preserve the parent span after checking every additional view | 5 matched executed bodies; 431 producer bodies checked | 0 demonstrated; WK pending | 16 paired C++ controls and 86 existing groups pass; no execution differential |

The scoped producer ledger removes **40 unknown writes** (36 stores, four
memory clears). All callback producers and scoped unknown effects remain.
Both scans retain identical IR operands and 21,126 unread definitions; no
partial target set becomes complete. [Named CSV](parent-effect-spans-20261014.csv).

| Leading callback group | Bodies / executed | CORE / image bodies reaching it |
|---|---:|---:|
| Dentry operations | 17 / 13 | 1,577 / 14,854 |
| Scheduler classes | 29 / 10 | 1,578 / 14,855 |

M2's existing reachability tool reads WK's saved native-adjusted graph;
reaches overlap and predict no gain. The greedy share remains **1,417**
obligations, including **942** unresolved-call bodies. WK's new SC regression
is `flush_tlb_one_user` (missing extern BTF `init_top_pgt`), prioritized next.
The completed open-boundary result is **76/1,012 closed**;
its largest SC causes are 222 unresolved bindings and 117 unresolved target
sets. That measurement predates this rule. Acceptance in a containing full
run remains pending; the last whole-image headline is **3,015 closed**.

LLVM 18.1.3; canonical IR/BTF read in place. Compressed paired commands,
outputs, source snapshots and failed BTF controls:
`results/sc-parent-effect-spans-20261014/evidence.tar.gz`.

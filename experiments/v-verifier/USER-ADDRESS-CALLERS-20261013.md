# User-address callers

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Recognize buffer/address support across every retained verifier-layout candidate; construct source user addresses as unknown values, including promoted parameters | Pending WK; 40 saved regression callers change, all Linux bodies unchanged | 2,048 separate-native pairs, zero differences; user-value global safe at 24 instructions |

One scoped host run checks all 40 affected functions from WK `025513Z`'s loss
table. Five capability controls require every candidate to expose both fields;
an absent or incomplete candidate refuses. Nominal BTF object matching stays
unchanged. The caller uses the admitting image's original prototype, exact
source pointer tags or an empty-expression parameter `dbg.value`; it supplies
no kernel memory capability for an address. Every call and body stays checked.

The other 48 losses remain: 24 nominal enclosing-object entry failures and 24
nullable `current_task` body failures through `bpf_this_cpu_ptr` (U's binding).
No per-CPU lowering or verifier change, original load loop or full run follows.
An initial reused REP control stopped at an old literal KOperation BTF ID with
zero BPF executions. The completed differential uses the existing generic
buffer family's address-only arm, fresh source typing and separate native Linux.

[CSV](USER-ADDRESS-CALLERS-20261013.csv) cites compressed raw
`results/v-user-address-callers-20261013/raw.tar.gz`. LLVM 18.1.3;
L1 `11d33b167c3e`, native Linux `b068d04e3e74`; budgets unchanged.

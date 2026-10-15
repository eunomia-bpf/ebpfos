# Typed-memory regression replay

| WK085237 V-owned losses | Size | Now admitted | Advanced without admission | Still rejected |
|---|---:|---:|---:|---:|
| Already-pushed V rules, scoped replay | 6 | 3 | 1 | 2 |

[Every regression and invalid-argument class member](TYPED-MEMORY-REGRESSIONS-20261015.csv):
`bprm_stack_limits`, `fpstate_reset`, `set_tracefs_inode_owner` now admit;
`vma_interval_tree_augment_rotate` reaches its body and rejects beyond a child
`rb_node`; both `rcu_segcblist_*` stores still reject. This compares WK's
saved result with newer landed lowering/common authority, without unique
commit attribution or execution credit. Differential execution is pending.

The RCU logs show constant-offset loads already produce
`rdonly_untrusted_mem(sz=0)`, which cannot satisfy a typed pointer store.
This is not repaired by bounding the array index or testing NULL. The VMA
child's enclosing allocation likewise remains an actual proof obligation.

A candidate common diagnostic caller removed the exclusion for a proved
writable enclosing-memory window. It was withdrawn: the VMA callback moved
back from its body bound failure to `fixed memory cannot erase typed write
authority`. Other verdicts and all3 admissions remain, but this earlier stop
is no progress. No product code from that candidate lands. Next: retain the
correct memory/object distinction and prove pointer-cell/container lifetime
through the typed model, without promoting untrusted memory to BTF pointers.

Raw `results/v-typed-memory-regressions-20261015/`:14 PoC and24 final paired
KVM loads cover all7 current invalid-argument cases plus the other5 V losses.
Nine of12 inputs exactly match WK; three are labelled reconstructions from
selected prepared originals. Both arms share each source and actual boot
5b663475275d /native image BTF, unchanged budgets, common landed type lowering
and source authority. The CSV retains per-root inserted-check counts;
runtime cost is unmeasured. The first host attempt used an old loop plugin
without the requested checked-backedge pass; it receives no KVM credit.
All failed attempts, frozen tools, selected inputs and logs are compressed.
Canonical IR/BTF/images were read in place. No whole-image/module batch,
native registration or verifier change; WK owns the next acceptance run.

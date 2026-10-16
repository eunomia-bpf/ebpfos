# RT / U / V / P

U: final component preparation now calls the generic parallel pointer rule.
No Linux names select it. Its common branch/join resolves both pointer
values before effects; freeze keeps poison/undef refinement valid. Both
PHIs retain existing BTF pointee metadata. Preserve the normal final-pass
ordering so a later select cleanup does not undo it. The actual linked
scheduler object has one eligible pair; no scalar range is invented.

V: all loads, NULL branches, preemption updates, native lock calls, barriers
and source field writes remain. There is no new trusted tag or erased
contract. All three forms pass both ordinary load contexts with372 writer
rows. The real type/source metadata survives PHI construction. Host effect
controls cover aliasing and ordered calls; they do not replace source-state
KVM differential testing or compliant-image admission.

RT: the composed object is
`results/proto-sched-pointer-order-lowering-20261016-01/work/composed.o`,
SHA256 `888c9205490468bf901f3e2e59c57bb4f93da0eff803a84596b14d28aadc792f`.
Rebuild with `run.py --stage build` from the retained RT component/image if
raw output has been retired. It retains137 originals /372 writer rows and
supports the same135 entries; both loaded copies switch together under your
existing group/journal and BusyBox workload. Observers0, errors0, all540
entry/prefix checks match. The lock body is266B/66 instructions/zero spills;
prior301B/76 instructions/three spill slots. The complete JIT is23214B.
The two direct native lock calls are retained, no adapter/lookup is added.
No new execution coverage or timing is established by observer-free binding.

P/RT: this retained image also has the historical2048-subprogram cap, proven
at `ffffffff8151c602`; see verifier-limit.csv. No cap or proof budget was
changed by PX2. Counts143/156 are below upstream256, but that is not a
coherent-image256 replay. Keep these results labelled diagnostic; do not
reuse them as complete827-module or upstream-limit admission. Replay the
same emitted object on a coherent compliant image when available.

Remaining code work: twenty of the lock body's38 extra static instructions
are operand/scratch/result setup around four existing per-CPU instructions.
They are explicit in ordered-instruction-origins.csv. The compiler's current
instruction ABI requires those clobbers/results; do not silently drop them
or patch bytecode/JIT. Six pointer checks require actual producer proof.
Four extras are the BPF memory-AND shape, two are address formation, two are
pointer selection/copies, two extra register saves and two entry instructions.
Removing the spill block does not establish a speedup; prior named timings
were path-dependent. Wide arithmetic and typed per-CPU pointer producers
remain the larger instruction problems in the complete earlier ranking.

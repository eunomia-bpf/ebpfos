# SRCU CPU storage follow-up — 2026-10-12

Two selected original bodies distinguish a missing lowering from a missing
pointer proof. **No compiler rule or annotation was added**.
[Key data](srcu-cpu-binding-20261012.csv). Raw:
`results/u-late-asm-witnesses-20261012/cpu-next*.gz` and `srcu-load/`.

`__srcu_read_lock` already emits with the existing loaded-root, constant-offset
GS rule. Its nineteen-instruction object reaches its own global body in KVM,
then rejects at **11 processed instructions**. Loading `srcu_struct.srcu_ctrp`
produces `percpu_untrusted_ptr_or_null_srcu_ctr`; stock `this_cpu_ptr` requires
a valid per-CPU pointer and refuses that value. The body is rejected and never
executed. Field authority does not establish either non-null state or pointer
trust. The source contains no NULL check before this counter update.

`srcu_notifier_call_chain` uses that same initial update, then increments an
unlock counter through a newly loaded `sda` pointer. Its index is a zero-extended
boolean from the original pointer comparison, selecting two offsets in the
source array. The latter GS `INC64m` remains unlowered. A finite-offset compiler
dispatch could remove that assembly stop, but cannot repair the initial
untrusted/nullable counter or the separate real `notifier_call_chain` closure.
That candidate is withheld before product edits or an execution fixture.
Construction, publication and the actual qualified pointer producer remain
the next memory obligations; no source check or unchecked annotation substitutes
for them. Zone and ring retain their previously recorded barriers.

The scoped extractor selects only these two functions from canonical IR in
place. The original `notifier_call_chain` is an unresolved source edge in this
diagnostic, not a placeholder. LLVM 18.1.3; the preceding U snapshot plus the
verified late-assembly correction; fixture-free L1 image `1d1d9af62b94`, kernel
`35c68d729ed4`, unchanged limits. No source entries execute and no native
differential is claimed for rejected SRCU. The correction's separate CPU-read
comparison remains in [its own analysis](late-asm-witnesses-20261012.md).

WK's later containing [six-hub check](../../archive/history/wk-runs/wk-hubs-20261012T034839264027Z.md)
confirms the late-assembly correction keeps the board unchanged, delta 0/0/0;
it measures neither SRCU original here. The active full run's compilation
checkpoint reports 195 gains and fourteen indirect-target losses, none of
which was previously admitted/closed; admission/closure is still pending.
Annotation count: **0 added / 1 total**.

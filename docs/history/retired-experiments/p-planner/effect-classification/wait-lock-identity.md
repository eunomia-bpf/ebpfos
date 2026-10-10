# Provider-side IRQ wait lock identity (2026-10-02)

LLVM 18.1.3 re-emitted `kernel/sched/build_utility.c` from the planner
build's saved Kbuild command, omitting only the two inventory plugins.
The current source and the E2 pinned source have identical SHA-256 hashes
for both `build_utility.c` and its included `wait.c`. This is a diagnostic
recompilation, not the original saved IR artifact.

In `do_wait_intr_irq`, the generated IR places `_raw_spin_unlock_irq`,
`schedule`, and `_raw_spin_lock_irq` in that order in basic block `25`.
Both lock calls receive the same SSA value `%0`, the wait-queue pointer.
Same-build object DWARF prints `wait_queue_head.lock` at byte offset zero;
the source passes `&wq->lock`, which explains the shared `%0` operand.
The no-signal path reaches the handoff block; signal paths return
`-ERESTARTSYS` without releasing the caller's lock. A generic IR audit
reports `same_operand_ordered_block`; valid IR fixtures with different lock
operands and reordered calls both report `unresolved`.

This establishes operand identity and order within the provider's handoff
block. It does not establish that each eventfd caller holds the matching
lock with IRQ state on entry, pointer lifetime through `schedule`, or a
typed L1 wait binding. The four contract occurrences and the planner cut
are unchanged. This was static analysis; no guest execution is claimed.

Raw re-emitted IR, saved compiler command, source hashes, DWARF layout,
positive report, and negative fixtures are under
`results/p-wait-lock-identity-20261002/`.

```sh
python3 tools/componentizer/plan/wait_handoff_ir.py \
  --ir results/p-wait-lock-identity-20261002/build_utility.ll \
  --function do_wait_intr_irq --unlock _raw_spin_unlock_irq \
  --schedule schedule --relock _raw_spin_lock_irq \
  --out results/p-wait-lock-identity-20261002/handoff.tsv
```

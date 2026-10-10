# Eventfd wait caller lock state (2026-10-02)

LLVM 18.1.3 re-emitted `fs/eventfd.c` IR from the saved planner Kbuild
command with the inventory plugins omitted. The source SHA-256 matches E2's
pinned source, and `opt-18 -passes=verify` accepts the IR. Same-build
`eventfd.o` DWARF places `eventfd_ctx.wqh` at byte offset 8 and
`wait_queue_head.lock` at offset 0.

Both eventfd wait calls pass the same SSA value as an earlier
`_raw_spin_lock_irq`: `%12` in `eventfd_read` and `%17` in `eventfd_write`.
Each is the IR address of `eventfd_ctx.wqh`. A bounded CFG audit follows
direct lock/unlock calls with that exact SSA operand. It finds the lock held
on every reachable path to the wait call in both functions, including the
loop backedges. The read path that unlocks early exits without reaching the
wait call. A valid IR fixture with an unlocked path reports `unresolved`, as
does a fixture that locks a different operand.

This establishes a same-SSA caller-held precondition for these two
same-build call sites, conditional on the provider returning with the lock
held as audited in [wait-lock-identity.md](wait-lock-identity.md). The screen
does not resolve aliases or pointer lifetime across `schedule`, and it is
not a typed L1 wait binding. The contract's four local/combined occurrences
and cut counts are unchanged. This is static analysis, with no new guest
execution claim.

Raw IR, saved command, compile log, LLVM fixtures, audit tables and source
details: `results/p-wait-caller-20261002/`.

```sh
python3 tools/componentizer/plan/wait_caller_ir.py \
  --ir results/p-wait-caller-20261002/eventfd.ll \
  --function eventfd_read --function eventfd_write \
  --out results/p-wait-caller-20261002/caller.tsv
```

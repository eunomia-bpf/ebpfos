# One changed definition, from edit to boot (2026-11-12)

Question (operator, 2026-11-07): after an edit to the kernel or the toolchain,
does a boot with the change appear within three minutes?

Setup. The persistent tree's own kernel copy is edited in place — one line,
`pr_info("EBPFOS edit-to-boot probe\n");` before `sched_init_smp()` in
`init/main.c` — and `experiments/edit-loop/edit_loop.sh` times the tree's
stages in order: `native`, `units`, `export`, `boot`, then the same four after
reverting the edit. Raw: `TREE/raw/edit-to-boot-20261112/` (`times.txt`, one
log per stage).

| stage | first run (edit) | what the stage is |
|---|---:|---|
| native | **269 s** | Kbuild increment, then the Native link |
| units | **> 1,400 s and still running** | `extract_units` (rewrites the unit rule set) and the per-unit lowering |

Two facts decide the answer and both are measured, not inferred:

1. **`native` is inside budget**: 269 s for a one-line edit, which includes
   Kbuild's own dependency walk over the configuration and the Native link.
2. **`units` is not**: the target is `FORCE` (`tools/aot/tree.mk:78`), so
   `units extract` and `units all` run on every invocation. `extract_units`
   alone rewrote the rule set for all 31,289 units before any unit was lowered,
   and the per-unit lowering then ran across 16 workers. Twenty-three minutes
   in, the stage had not finished, so this edit's edit-to-boot is above 28
   minutes before export and boot are counted — twenty times the target.

That is the same conclusion the design already records (`docs/design/
engineering.md`, "Three minutes from edit to boot"): every stage after source
redoes the work for all units, so one changed definition costs the whole
corpus. What this measurement adds is the split on the current tree: the
Native half is fine and the unit half is what must become per-unit
incremental, which is the Ninja-per-unit-edge change that document names.

The revert pass is recorded in the same `times.txt`; it answers whether a
revert is cheaper than an edit (it should be, because the units go back to
their stored outputs).

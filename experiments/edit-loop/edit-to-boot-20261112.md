# One changed definition, from edit to boot (2026-11-12)

Question (operator, 2026-11-07): after an edit to the kernel or the toolchain,
does a boot with the change appear within three minutes?

Setup. The persistent tree's own kernel copy is edited in place — one line,
`pr_info("EBPFOS edit-to-boot probe\n");` before `sched_init_smp()` in
`init/main.c` — and `experiments/edit-loop/edit_loop.sh` times the tree's
stages in order: `native`, `units`, `export`, `boot`, then the same four after
reverting the edit. Raw: `TREE/raw/edit-to-boot-20261112/times.txt`, one log
per stage.

| stage | with the edit | after reverting | what the stage is |
|---|---:|---:|---|
| sync | — | 0 s | restore the checkout's file |
| native | **269 s** | **14 s** | Kbuild increment, then the Native link |
| units | **2,390 s** | **22 s** | `extract_units` and the per-unit lowering |
| export | **1,267 s** | **29 s** | one guest, every object loaded |
| boot | **252 s** | **143 s** | link the image and boot it against Native |
| **total** | **4,178 s = 69.6 min** | **208 s = 3.5 min** | |

**One changed definition costs 69.6 minutes; reverting the same definition
costs 3.5 minutes.** The revert is inside the three-minute target on the
build half (208 s) and the edit is 23 times outside it. That contrast is the
finding: the tree *can* reach a booted result quickly, and the cost is not the
work a single definition needs.

Where the edit's time goes:

- **units: 2,390 s (57% of the edit).** The stage was a `FORCE` target
  (`tools/aot/tree.mk`), so `units extract` rewrote the rule set for all
  31,517 units before any unit was considered, and every unit then re-lowered.
  `units.mk` was already per-unit incremental (`stages.mk` gives each unit one
  edge per stage, watching only its previous bitcode and its own plugin); the
  force made that unreachable. Fixed in `38d17dd0c3`: the linked IR the kernel
  edit changes is now the trigger. The revert's 22 s on the same stage is what
  the incremental path looks like when nothing has to be redone.
- **export: 1,267 s (30%).** Reverting costs 29 s, so this is the reload of
  every object whose verifier inputs changed, not the guest.
- **native: 269 s (6%)** against the revert's 14 s: Kbuild's dependency walk
  and the LTO relink of one changed object.
- **boot: 252 s** against 143 s: the image link plus the paired boots.

Measured after the `units` fix (`38d17dd0c3`): the next edit_loop run
(`TREE/raw/edit-to-boot-after-20261112/`) is what says how much of the 2,390 s
it removes; this file records the before, which is complete.

The verdict for the operator's three-minute target on this tree, with the
`units` fix in place but not yet timed: `native` (269 s) and `boot` (143–252 s)
are each at or just above the budget on their own, so the loop's floor is the
sum of the stages that must run. Reaching three minutes needs the boot stage
and the native relink to overlap, or a boot that reuses the native image
without relinking — a design question, not a tuning one.

# Red-black node reuse phases

Question: does erase/replacement make an `rb_node` a fresh record, and does
`RB_CLEAR_NODE` clear its child pointers for a construction-phase contract?

Setup: one native Linux KVM guest, one vCPU, private trees of 1, 2, 3, 7, 15,
31 and 63 nodes. Ascending, descending and median-first insertion; every
victim; erase and replacement. Each of 732 cases observes zeroed, linked,
detached, cleared and reused states. Linux's helpers are unchanged. All
objects stay allocated until the case ends. No concurrent reader or BPF runs.

Result: all 732 detached nodes retain their original fields and do not report
`RB_EMPTY_NODE`. Clearing sets the self marker in all cases and leaves both
children unchanged: 348 retain at least one child, including 342 with two.
All 366 replacements copy the original fields into the replacement. Reuse
through `rb_link_node` clears both children in all 732 cases. All 2,928
membership/order/parent/color/black-height checks pass.

What it teaches: the empty marker, tree membership and child nullability are
different facts. A zeroed node also does not report empty. Clearing a detached
node does not reset its child fields or make its masked parent a tree parent.
This supports U's phase analysis; it grants no typed-pointer authority,
all-writer invariant, verifier admission or reuse safety with readers.

[Analysis](analysis.md), [cases](cases.csv), [matrix](matrix.csv),
[summary](summary.csv), [guest](guest.csv), [attempts](attempts.csv).
Raw: `results/proto-rb-node-reuse-phases-20261011/`, compressed and retained;
`corrected/` is the one successful KVM run. Existing
[memory-model](../../../../../archive/lessons/typed-memory-model.md) and
[Linux macro](../../../../../archive/lessons/linux-current-macro-is-not-a-local-variable.md)
lessons are updated. No product change, whole-image batch or timing study.

```sh
python3 experiments/proto/archive/typed-memory/rb-node-reuse-phases/run.py --out results/<fresh-run>
python3 experiments/proto/archive/typed-memory/rb-node-reuse-phases/extract.py --raw results/<fresh-run>
```

The runner reads the native image and frozen header archive named in `run.py`.
The C module measures native Linux; Python orchestrates and extracts tables.

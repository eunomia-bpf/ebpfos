# Persistent delta for the fixed hub board

Raw: `results/wk-20261011T235356Z/hub-delta-publication/`. [CSV extract](wk-20261011T235356Z-hub-delta-publication.csv).

The automatically published board replaced the manual scoped delta note with its ordinary revision/evidence note. `observed-board.json.gz` retains that board. The publisher now calculates and records compiled, named own-body and closure deltas for the same six requested hubs, and separately records diagnostic text changes. It follows the previous completed raw result through the board's recorded raw path or the existing older-format evidence link. The saved comparison is reused on repeated publication of a run. Callee-set growth does not become a false hub gain.

The actual `results/wk-hubs-20261012T004324528629Z` versus `results/wk-hubs-20261012T004257742890Z` readback gives fixed-hub totals 2 compiled/0 own-body admitted/0 closed in both runs: delta 0/0/0, no diagnostic changes. The broader real-callee scope remains 10/4/4; those four admitted helpers are not admitted hubs. `actual-comparison.json.gz` retains that calculation. Both scoped analyses/CSVs were already pushed; this host publication change adds no KVM verdict.

Eleven host hub/controller/board tests pass. They cover growth of the real-callee set without a hub-count gain, named root success followed by a later callee barrier without fabricated closure, unavailable first comparison, and lookup of an actual temporary older-format result. Reproduce with `cd archive/experiments/wk-whole-kernel && python3 -m unittest test_hub_checks test_hub_board`. Exact changed sources and `tests.log.gz` are compressed alongside the observation. These are orchestration controls, with zero compiler/KVM calls.

The running full batch and scoped watcher are untouched. Subsequent child processes adopt this publisher normally; private compiler sources stay frozen to their selected pushed revision and P9 keys/budgets remain unchanged. Each measured comparison joins its pushed analysis/CSV; raw retirement keeps its existing publication ordering.

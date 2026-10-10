# A prepared retry reused an obsolete native oracle

The typed-store topology control changed its private LRU initializer to keep
`next_inactive_rotation` valid for the source node type. Candidate fixture code
rebuilt, but `--prepared` reused the native executable compiled with the previous
initializer. The first insertion comparison matched **48/64** snapshots: on an
active-node input with bit 3 set, native rotation index was 6 and BPF was 4.
That difference preceded insertion and was not a compiler/verifier semantic
failure. Both runs are retained in `results/u-modeled-store-20261010/`.
[Analysis and two-stage CSV](../../experiments/u-imports/typed-store-modeled-lifetime-20261010.md),
[detailed snapshots](../../experiments/u-imports/typed-store-effects-20261010.csv).

Rebuilding the native driver from the current initializer gives **64/64**
identical insertion snapshots with the same candidate image. `run.py` now
rebuilds that small driver on a prepared retry. Rebuilding is inexpensive and
catches this observed mismatch without inventing a broader identity gate.
Preparation caching is useful for unchanged canonical extraction and BPF
compilation, but it cannot make a changed oracle's old executable current.

Compare initial state and every affected field, not only return values: a
return-only insertion check would have missed this trap. Here all fourteen
list edges, counts, rotation, node CPU/type/ref/pending-free and result are
compared. Padding and general lifetime are not proven. The real LRU BPF writer
still rejects, so its native outputs are explicitly unmatched.

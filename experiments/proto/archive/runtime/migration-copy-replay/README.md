# Replaying a completed migration step

**Question.** Does retaining a successful migration claim make replaying
the copy safe after the first copy has finished and new-layout code has
written the record?

**Setup.** A 40-byte record holds counter and marker words, a sum, call
count and version tag. CPU 2 claims busy by compare/exchange; a CPU-1
claim loses. A later invocation swaps the fields and
publishes ready. A new-layout counter write and CPU-1 read complete before
the owner re-enters the copy step with its saved winning-claim observation.
Sixteen trials each cover no migration, one copy, replay using the saved
claim, and replay that checks the current busy tag. A separate native Linux
KVM guest runs the same C field operations on a fixed record. Each compiled
step invokes the same admitted TC program.

**Result.** All 16 saved-claim replays per guest swap the fields back while
the tag remains ready. The next read returns the marker; the next write
updates the marker and leaves the counter short of its expected value.
All 16 current-tag controls skip the completed copy, and both they and the
one-copy controls preserve the actual no-migration history. Native and
stock JIT match all 128 combined trials and 2,560 state rows: 496 source
entries, 192 writes, 128 reads, 96 claims and 64 applied copies per guest.
All 64 stock loads admit; unexpected errors and recursion misses are zero.

**What it teaches.** Selecting one migrator does not ensure its continuation
executes once. A saved claim describes an earlier event; re-entry must
respect completed progress. Checking the current tag skips the ordered
replay here, but does not establish exclusion between simultaneous copies.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [maps](maps.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[lesson](../../../../../archive/lessons/migration-continuation-replay.md).
Compressed raw: `results/proto-migration-copy-replay-20261011-01/`.
The first build and both real KVM boots succeed. All compressed primary
evidence is retained and untracked.

```sh
python3 experiments/proto/archive/runtime/migration-copy-replay/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-copy-replay/extract.py --run results/NEW-RUN
```

C is fixture input, C++ controls libbpf's C API, and Python builds, runs
and extracts. The continuation and migration are explicit fixture code;
there is no compiler transformation or generated migration. No product,
image, kernel or verifier changes are made. Canonical IR, BTF and images
are not copied.

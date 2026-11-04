# Releasing read access between two field loads

**Question.** Does releasing an object's access reservation after the first
field load protect the result of a read that still needs a second field?

**Setup.** CPU 2 reserves the original layout, reads the counter and holds
before reading the marker through its already selected field address. It
releases either before or after that second load. CPU 1 tries to claim and
migrate the object while the reader is held. A third policy waits for reader
return; an unchanged cohort supplies the actual pair and following history.
Sixteen trials per policy run in separate native and stock-JIT KVM guests.

**Result.** Per guest, all **16 releases before the second load** permit
migration between the loads. The held reader gets the original counter twice,
and its weighted result is wrong. All **16 reservations through the second
load** block the first migration claim and preserve the pair. All **16
return-before-claim controls** preserve it too. Later reads, writes and final
object state match the unchanged cohort under every policy.

Native and JIT match **128 trials, 1,280 shared snapshots and 256 actor reports**.
Each guest executes 432 entries and 64 held pair reads, with zero unexpected
errors, recursion misses or diagnostic timeouts. All **64 stock loads admit**:
364 BPF instructions, 1,867 JIT bytes, unchanged 1,000,000 verifier work limit.
First builds, both guests and first independent extraction succeed.

**What it teaches.** A read can return the wrong logical fields without
changing the object. Its reservation must cover the remaining loads if
migration uses that reservation to decide when it may change field meanings.
Correct final state and correct fresh calls do not establish correct calls
that were already in flight. This measures one controlled read boundary.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv) and
[extended migration lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains in `results/proto-migration-read-release-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-read-release/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-read-release/extract.py --run results/NEW-RUN
```

C supplies fixture bodies, C++ controls libbpf's C API, and Python builds,
runs and extracts. No product, image, kernel or verifier code changes;
canonical IR, BTF and images are reused in place.

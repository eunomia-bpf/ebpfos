# Claiming a migration and completing it

**Question.** Does changing an object's version tag atomically to select one
migrator also make the object's new field layout ready for other callers?

**Setup.** A 40-byte array-map record holds a counter, marker, sum, call
count and version tag. Migration swaps the counter and marker words.
After an original counter write, CPU 2 claims migration with compare/exchange;
a separate CPU-1 thread attempts the same claim and reads before the copy.
CPU 2 then copies and publishes ready; CPU 1 reads again. Sixteen trials
each compare no migration, publishing ready at claim time, and claiming
busy until copying finishes. Every step is a separate invocation of the
same admitted TC program. A separate native Linux KVM guest executes the
same C field operations on a fixed record.

**Result.** Both migration policies select exactly one winner in every
trial. All 16 early-ready trials per guest read the marker as the counter
before copying. All 16 busy controls defer that read and obtain the counter
after copying. All following reads, writes and final states match the
actual no-migration history. Native and stock JIT match all 96 combined
trials and 1,536 state rows: 288 source entries, 96 writes, 96 reads,
64 claims and 32 copies per guest. All 48 stock loads admit; unexpected
errors and recursion misses are zero.

**What it teaches.** A successful atomic claim selects a migrator; it does
not complete the field transfer. Other callers need a representation of
unfinished migration before they select a layout. This ordered experiment
does not establish exclusion or memory ordering for simultaneous accesses
during copying.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [maps](maps.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw: `results/proto-migration-claim-ready-20261011-01/`.
The first build and both real KVM boots succeed. All compressed primary
evidence is retained and untracked.

```sh
python3 experiments/proto/archive/runtime/migration-claim-ready/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-claim-ready/extract.py --run results/NEW-RUN
```

C supplies fixture input, C++ controls libbpf's C API, and Python builds,
runs and extracts. This is explicit fixture code, not a compiler pass or
generated migration. No product, image, kernel or verifier changes are
made; canonical IR, BTF and images are not copied.

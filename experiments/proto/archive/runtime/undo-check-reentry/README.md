# An undo identity check across re-entry

**Question.** Can a migration undo split into two compiled steps safely use
a saved successful identity comparison after the hash-map key is replaced?

**Setup.** A migrated 40-byte counter/marker record has an undo log containing
its key and allocation identity. After a real map-capacity failure, the first
step compares the current record with that identity and saves a permit.
A separate CPU-1 thread deletes it and creates a fresh record at the same key.
The second step on CPU 2 looks up the key again and applies undo. Sixteen
trials each cover no migration, saved comparison alone, re-checking identity
when applying, and delaying reuse until application finishes. Each step is
a separate invocation of the same stock-admitted TC program. A separate
native C fixture in a Linux KVM guest runs the same field operations with
C++ allocated records and an explicit one-record capacity limit.

**Result.** All 16 saved-comparison trials per guest check original identity
A successfully, then apply the inverse field swap to unrelated record B.
The fresh record's state and following counter/reader returns are wrong.
All 16 re-check controls skip B; all 16 delayed-reuse controls restore A
before reuse. Both preserve the actual no-migration history of B.
Native and JIT match all 128 combined trials and 1,280 stage rows:
624 source entries, 128 counter calls, 48 successful identity comparisons
and 64 expected insertion failures per guest. All 64 stock loads admit;
unexpected errors and recursion misses are zero.

**What it teaches.** Saving a comparison result does not retain the object
it described. A compiler continuation must preserve the association with the
object, or validate the freshly selected target when execution resumes.
This ordered control does not establish exclusion during an applying step.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [maps](maps.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[extended lesson](../../../../../archive/lessons/migration-key-reuse.md).
Compressed raw: `results/proto-undo-check-reentry-20261011-01/`.
The first build and both real KVM boots succeed. All expected -7 insertion
errors remain in the extract; compressed raw is retained and untracked.

```sh
python3 experiments/proto/archive/runtime/undo-check-reentry/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/undo-check-reentry/extract.py --run results/NEW-RUN
```

C is fixture input, C++ controls libbpf's C API, and Python only builds,
runs and extracts. No product, image, kernel or verifier changes are made;
canonical IR, BTF and images are not copied. The split is explicit fixture C,
not an automatic compiler transformation or general migration protocol.

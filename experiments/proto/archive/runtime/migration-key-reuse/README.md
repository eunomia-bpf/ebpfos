# Undoing migration after a hash-map key is reused

**Question.** If a migrated object is deleted and another object is created
at its key before migration aborts, does undo by key restore the right object?

**Setup.** A one-entry hash map holds a 40-byte counter/marker record.
Migration swaps the two fields and records key 0 and the object's identity.
A separate thread on CPU 1 deletes the record and creates a fresh record at
key 0 between the manager's migration and undo on CPU 2. An insertion at
key 1 fails with `-E2BIG`, causing abort before any new code is published.
Sixteen trials each compare no migration, undo by key alone, undo with an
identity comparison, and delaying reuse until undo finishes. Stock admitted
code performs map creation, deletion, field operations and undo. A separate
native C fixture in a Linux KVM guest uses independently allocated records
and the same field operations, with an explicit one-record capacity limit.

**Result.** Undo by key alone swaps the new record's fields in all 16 trials
per guest. Its following original-code counter and reader returns differ
from the actual no-migration history. All 16 identity-checked controls skip
the unrelated record and preserve its history. All 16 delayed-reuse controls
undo the original object and then preserve the new record's history.
Native and JIT match all 128 combined trial rows and 1,152 stage rows:
560 source entries, 128 counter calls, 48 migrations and 64 insertion
failures per guest. All 64 stock loads admit; unexpected errors and recursion
misses are zero.

**What it teaches.** A key identifies a current map binding, not an allocation
across deletion and reinsertion. An undo record must still identify the
object whose fields it changed, or population changes must remain excluded
through recovery. Bounds checking alone cannot establish that association.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [maps](maps.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[lesson](../../../../../archive/lessons/migration-key-reuse.md).
Compressed raw: `results/proto-migration-key-reuse-20261011-01/`.
The first build and both KVM boots succeed. All expected insertion errors
remain in the extract; raw stays untracked and compressed.

```sh
python3 experiments/proto/archive/runtime/migration-key-reuse/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-key-reuse/extract.py --run results/NEW-RUN
```

C is fixture input, C++ controls libbpf's C API, and Python only builds,
runs and extracts. No product, kernel, verifier or image changes are made;
canonical IR, BTF and images are not copied. The field migration is explicit
fixture C, identities are distinct in this bounded run, and publication,
general object discovery and allocation-identity generation remain open.

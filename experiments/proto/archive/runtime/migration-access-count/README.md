# Releasing one of two active writers before migration

**Question.** Can clearing a shared active-access count when one writer returns
erase another writer's reservation and permit migration too early?

**Setup.** CPU 2 reserves original-layout access and holds before its field
increment. CPU 1 reserves a second access, increments the counter and returns.
Its release either clears the shared count or subtracts its own reservation.
Migration tries to claim the object while CPU 2 remains held. A third policy
waits for both writers to return before claiming; an unchanged cohort supplies
the actual counter history. Sixteen trials per policy run in separate native
and stock-JIT KVM guests.

**Result.** Per guest, all **16 shared-count clears** erase the held writer's
reservation and permit migration. That writer then increments the migrated
marker through its original field offset; its return, subsequent reads, final
counter, marker and sum are wrong. All **16 own-count decrements** retain the
other reservation and block the first claim. Migration after its release
preserves every value and return. All **16 return-before-claim controls** also
preserve the history, despite the clearing policy's incorrect count.

Native and JIT match **128 trials, 1,408 shared snapshots and 256 actor reports**.
Each guest executes 496 entries and 64 held writes, with zero unexpected
errors, recursion misses or diagnostic timeouts. All **64 stock loads admit**:
247 BPF instructions, 1,306 JIT bytes, unchanged 1,000,000 verifier work limit.
Builds and both guests succeed first time. One host extraction field-count
error is corrected and retained.

**What it teaches.** Returning one writer does not settle another writer's
access. Release must preserve the remaining reservations if migration uses
that count to decide when it may change fields. The measured control subtracts
one reservation; it does not establish a general access or replacement protocol.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv) and
[extended migration lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains in `results/proto-migration-access-count-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-count/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-count/extract.py --run results/NEW-RUN
```

C supplies fixture bodies, C++ controls libbpf's C API, and Python builds,
runs and extracts. No product, image, kernel or verifier code changes;
canonical IR, BTF and images are reused in place.

# An access reservation protects its own object

**Question.** Can an outer call's reservation on object A protect its helper's
saved field address in a different object B while B is migrated?

**Setup.** CPU 2 reserves A, updates A and holds before a direct helper updates
B through its saved counter address. One policy relies on the reservation on
A; another reserves B separately before selecting that address. CPU 1 closes
B to new callers and tries to copy it while the outer call is held. A third
policy waits for outer return before closing B; an unchanged cohort supplies
the actual history. Sixteen trials per policy run in separate native and
stock-JIT KVM guests.

**Result.** Per guest, all **16 reservations on A without a reservation on B**
allow B to migrate while the outer call remains active. The helper then updates
B's marker through its original counter address. Its return, later reads,
B's final counter, marker and sum are wrong. All **16 separate reservations on
B** make the early copy reject until B's access completes, and all **16
return-before-close controls** preserve every value and return. A's state is
correct under every policy. All **48 independent late writers to B** reject.

Native and JIT match **128 trials, 3,072 shared object snapshots and 256 actor
reports**. Each guest executes 480 entries and 64 held outer calls, with zero
unexpected errors, recursion misses or diagnostic timeouts. All **64 loads admit**:
402 BPF instructions, 2,134 JIT bytes, three functions and the unchanged
1,000,000 verifier work limit. First builds, both guests and first extraction
succeed.

**What it teaches.** A helper may use access already owned by its caller only
for an object covered by that access. Owning A does not keep B's field meanings
stable, even when both objects have the same type and every address is valid.
This measures one call spanning two objects, not a general replacement runtime.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[object states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv) and
[extended migration lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains in `results/proto-migration-access-object-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-object/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-object/extract.py --run results/NEW-RUN
```

C supplies fixture bodies, C++ controls libbpf's C API, and Python builds,
runs and extracts. No product, image, kernel or verifier code changes;
canonical IR, BTF and images are reused in place.

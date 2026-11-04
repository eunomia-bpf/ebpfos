# Readiness when publishing from an owned payload

**Question.** After successful publication from a claimed payload, does releasing
the original claim also make the new continuation executable if it carries the
copied preparation phase?

**Setup.** A parent leaves one accepted continuation. CPU 2 claims its payload
active 1→2, reserves another pending contribution, publishes a new continuation
in a separate slot/binding and holds before releasing the original claim.
Compare copying active two into the new record with publishing active one
(ready). CPU 1 tries both continuations during the hold. Both policies release
the original claim 2→1 and retry consumers before layout copying. Sixteen trials
per policy run the same C steps in separate native Linux and stock-JIT KVM guests.

**Result.** All **16 ready records per guest** complete during the hold;
the original continuation then completes, pending drains to zero and copying
succeeds. All **16 copied-phase records per guest** remain unclaimable, even
after successful original-claim release: the original completes but pending
stays one, access stays held, and copying and reads refuse. Markers stay intact.

Native/JIT match **64 cases / 960 snapshots / 128 reports / 896 entries**.
All **32 stock loads admit** (496 BPF instructions / 2,611 JIT bytes), with
unchanged verifier budgets. First builds, guests and extraction pass; timeouts,
recursion misses and unexpected execution/helper errors are zero.

**What it teaches.** Original-payload ownership and new-work readiness are
separate state transitions. Successful insertion and release of the original
claim cannot repair a new record published with a private preparation phase.
This is a finite schedule, not a general compiler lowering or ownership proof.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential](differential.csv), [admission](admission.csv), [maps](maps.csv),
[layouts](layouts.csv), and the
[existing lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Raw: `results/proto-migration-access-publication-handoff-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-publication-handoff/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-publication-handoff/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python orchestrates and extracts.
Canonical IR, BTF, libraries and images are reused in place.

# Publication ownership across cancellation

**Question.** If cancellation removes a held submission's pending contribution,
may its producer still publish successfully? Does claiming publication ownership
before inserting the record preserve access until all published work finishes?

**Setup.** A parent takes one reservation, increments a counter, publishes key
0 in a capacity-two kernel HASH map and returns. Admission closes. CPU 2 adds
another pending contribution and holds before key 1 publication. CPU 1 attempts
cancellation. Three policies publish anyway, claim publication after cancellation,
or claim it before cancellation. Both continuations are then attempted, with a
layout-copy attempt between them. Sixteen trials per policy run in separate
native Linux and stock-JIT KVM guests; both use actual kernel maps.

**Result.** All **16 publications after successful cancellation per guest**
really insert key 1. Its contribution was removed, so key 0's completion releases
access too early. Copying succeeds and key 1 updates the marker instead of the
counter, then underflows pending. All **16 claims after cancellation** reject
125 and skip publication; key 1 remains absent and the admitted update is
preserved. All **16 publication-first claims** refuse cancellation with 125,
really publish key 1 and preserve both updates before copying.

Native/JIT match **96 trials / 1,248 snapshots / 192 reports / 1,152 entries**.
All **32 attempted second publications per guest succeed**; sixteen are skipped
before calling the helper. All **48 stock loads admit**: 507 BPF instructions,
2663 JIT bytes, 2 functions, unchanged verifier budgets. First builds,
guests and extraction pass; zero timeouts, recursion misses or unexpected errors.

**What it teaches.** Cancellation that removes accounting must prevent later
publication, or lose to publication ownership and leave that accounting intact.
These finite schedules exercise both ownership orders; successful map insertion
alone does not establish correct access lifetime or drain.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-publication-success-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-publication-success/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-publication-success/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

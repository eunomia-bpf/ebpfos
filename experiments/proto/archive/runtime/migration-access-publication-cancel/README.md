# Cancellation and failed-publication cleanup ownership

**Question.** Can cancellation and failed-publication cleanup both remove the
same pending-work contribution, allowing an existing continuation's state to move?

**Setup.** A parent takes one reservation, increments a counter, publishes key
0 in a capacity-one kernel HASH map and returns. Admission closes. CPU 2 adds a
second pending contribution and holds before publishing key 1. CPU 1 cancels
that contribution. Real publication then fails because key 0 still occupies
the map. Cleanup either subtracts unconditionally or first claims the
contribution. A control fails and claims cleanup before cancellation. Sixteen
trials per policy run in separate native Linux and stock-JIT KVM guests; both
use actual kernel maps.

**Result.** All **48 second publications per guest fail -E2BIG=-7**. All **16
unconditional cleanups** remove the cancelled contribution twice, release
access while key 0 remains pending, and allow copying. Key 0 then increments
the marker instead of the counter and underflows the pending count. All **16
claimed cleanups** skip an already-cancelled contribution, preserving key 0's
access and update. All **16 failure-first controls** also preserve the update;
the later cancellation rejects 125.

Native/JIT match **96 trials / 1,248 snapshots / 192 reports / 1,056 entries**.
All **48 stock loads admit**: 468 BPF instructions, 2482 JIT bytes,
2 functions, unchanged verifier budgets. First builds, guests and
extraction pass; zero timeouts, recursion misses or unexpected errors.

**What it teaches.** Subtracting from the current count still requires owning
that contribution. Two cleanup actors need one successful claim before either
subtracts. Balanced reservation totals alone miss premature release. These
finite failure schedules do not establish successful-publication cancellation,
general drain or code retirement.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-publication-cancel-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-publication-cancel/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-publication-cancel/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

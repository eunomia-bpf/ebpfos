# Cleanup when publication fails after an ownership claim

**Question.** After a producer claims publication ownership, what state must
failure cleanup claim to remove its pending contribution? Does this remain
correct when the stored continuation completes during the held publication?

**Setup.** A parent takes one reservation, increments a counter, publishes key
0 in a capacity-one kernel HASH map and returns. Admission closes. CPU 2 adds a
second pending contribution, claims publication ownership 1→2 and holds before
key 1 publication. Cancellation refuses the publisher-owned state. CPU 1
completes key 0; publication then really fails. Cleanup compares either the old
cancellable state one or its publisher-owned state two. A control fails and
cleans up state two before key 0 completes. Sixteen trials per policy run in
separate native Linux and stock-JIT KVM guests; both use actual kernel maps.

**Result.** All **48 second publications per guest fail -E2BIG=-7** after a
successful publication claim. All **16 old-state cleanup comparisons** receive
two, skip subtraction and retain a phantom contribution and reservation after
the sole stored continuation finishes. Copying and reading reject 16. All **16
publisher-state cleanups** remove the failed contribution, release access and
preserve updates. All **16 failure-before-completion controls** also finish
correctly. No policy changes the marker, loses an update or underflows pending.

Native/JIT match **96 trials / 1,344 snapshots / 192 reports / 1,152 entries**.
All **48 stock loads admit**: 518 BPF instructions, 2747 JIT bytes,
2 functions, unchanged verifier budgets. First builds, guests and
extraction pass; zero timeouts, recursion misses or unexpected errors.

**What it teaches.** A publication claim changes which actor owns cleanup.
The failed publisher must release its current owned state, then remove its own
contribution from the current count. Returning the real publication error and
refusing cancellation do not establish that cleanup released access.
These finite schedules do not establish general drain or retirement.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-publication-claim-failure-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-publication-claim-failure/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-publication-claim-failure/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

# Rolling back failed publication while other work completes

**Question.** If another continuation finishes while a new publication fails,
may cleanup restore the saved pending-work count, or must it subtract only the
failed contribution from the current count?

**Setup.** A parent takes one reservation, increments a counter, publishes key
0 in a real capacity-one kernel HASH map and returns. Admission closes. CPU 2
reserves another pending contribution, increasing 1→2, then holds before
publishing key 1. CPU 1 completes key 0. The second publication fails because
key 0 still occupies the map. Three policies restore the saved count, subtract
the failed contribution, or fail and restore before key 0 completes. Sixteen
trials per policy run in separate native Linux and stock-JIT KVM guests. Both
use actual kernel maps.

**Result.** All **48 second publications per guest fail -E2BIG=-7**, leaving
key 1 absent. All **16 stale count restores** leave pending=1 and access held
after the sole stored continuation has finished; copying and reading reject 16.
All **16 own-contribution subtractions** reach zero, release access and preserve
the successful updates. All **16 failure-before-completion controls** also
finish correctly. No policy changes the marker or loses a successful update.

Native/JIT match **96 trials / 1,248 snapshots / 192 reports / 1,056 entries**.
All **48 stock loads admit**: 415 BPF instructions, 2151 JIT bytes,
2 functions, unchanged verifier budgets. First builds, both guests and
first extraction pass; timeouts, recursion misses and unexpected errors are zero.

**What it teaches.** Restoring a shared count from before submission can erase
another completion's accounting. Cleanup must remove its own failed contribution
from the current count. Only these finite schedules and a real capacity failure
are measured; general publication failures and drain remain open.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-failure-rollback-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-failure-rollback/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-failure-rollback/extract.py --run results/NEW-RUN
```

C is fixture input; C++ controls libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

# Cleanup after a pending-count reservation is refused

**Question.** When a pending-count comparison loses to another producer, may
error cleanup subtract a contribution that the refused attempt never added?

**Setup.** A parent takes one reservation, increments a counter, publishes key
0 in a capacity-three kernel HASH map and returns. Admission closes. CPU 2
samples positive pending one and holds before its compare-and-increment. CPU 1
reserves 1→2 and really publishes key 2. CPU 2 resumes; its comparison expects
one and receives two. Policies subtract during refusal cleanup or leave the
count untouched. A control reserves before the competitor and later publishes
key 1 successfully. Continuations run separately, with layout-copy attempts
between them. Sixteen trials per policy run in separate native Linux and
stock-JIT KVM guests; both use actual kernel maps.

**Result.** All **32 held comparisons per guest reject with 11** after a
competing producer increases the still-positive count. All **16 subtractions
after refusal** remove a contribution the rejected attempt never owned.
Key 0 then releases access too early, copying succeeds with key 2 pending, and
key 2 updates the marker instead of the counter, then underflows pending.
All **16 untouched refusals** preserve the competitor's access and update.
All **16 reserve-first controls** preserve all three continuation updates.
All attempted publications succeed; rejected reservations skip the map helper.

Native/JIT match **96 trials / 1,440 snapshots / 192 reports / 1,344 entries**.
All **48 stock loads admit**: 497 BPF instructions, 2550 JIT bytes,
2 functions, unchanged verifier budgets. First builds, guests and
extraction pass; zero timeouts, recursion misses or unexpected errors.

**What it teaches.** Failure cleanup must distinguish refusal before acquiring
a contribution from failure after acquiring one. Subtracting current pending
is valid only for a contribution the attempt actually added. Balanced final
reservation/release totals miss premature release in this measured race.
Retries and general contention remain open.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-reservation-refusal-cleanup-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-reservation-refusal-cleanup/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-reservation-refusal-cleanup/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

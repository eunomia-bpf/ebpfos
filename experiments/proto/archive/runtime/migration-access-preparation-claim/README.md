# Claiming the payload before preparation

**Question.** Does claiming a bound payload before overwriting it exclude
consumption until failed-publication cleanup restores the accepted work? Is a
claim attempted after consumption enough?

**Setup.** A parent returns with one continuation at binding key 0. CPU 2
reserves another pending contribution, writes a prepared payload and really
fails insertion into a full binding HASH. It holds before cleanup while CPU 1
tries the accepted continuation. Compare active 1→2 ownership before the write,
a claim attempted after consumption, and preparation in a distinct unbound slot.
A refused late claim skips restoration. After cleanup, the continuation is tried
again, copying changes the layout, and another claim is tried. Sixteen trials
per policy execute in separate native Linux and stock-JIT KVM guests with
shared payload storage.

**Result.** All **16 early claims per guest** exclude the held-stage consumer
(active two), restore the original increment after the actual binding failure,
and preserve the accepted sum. All **16 late claims per guest** find active zero
and refuse restoration: replay is prevented, but the completed entry used the
prepared increment and the counter is **two too high**. All **16 distinct-slot
controls per guest** preserve the sum. Every policy preserves the marker,
drains pending to zero and releases access once; none revives completed work.
All **48 binding failures per guest are actual -E2BIG (-7)**.

Native/JIT match **96 execution cases / 1,248 snapshots / 192 reports / 1,152
entries**, including the wrong-sum policy. All **48 stock loads admit**: 538 BPF
instructions, 2,836 JIT bytes and unchanged verifier budgets. First builds,
guests and extraction pass; timeouts and unexpected execution errors are zero.

**What it teaches.** Ownership acquired before the reachable payload write
preserves this fixture's accepted work. A later failed claim avoids stale-state
restoration but cannot undo the increment already observed and applied.
This finite claim protocol is not a general compiler lowering or ownership proof.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential results](differential.csv), [admission](admission.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Compressed raw remains under
`results/proto-migration-access-preparation-claim-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-preparation-claim/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-preparation-claim/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

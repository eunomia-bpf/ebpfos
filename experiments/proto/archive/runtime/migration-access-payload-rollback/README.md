# Restoring a payload after its continuation completed

**Question.** Can restoring a saved continuation record after failed publication
make already-completed work claimable again?

**Setup.** A returned parent publishes one continuation. CPU 2 reserves another
contribution, saves and overwrites that payload, then really fails insertion
into a full binding HASH. It holds before restoration and count cleanup. CPU 1
claims and completes the accepted continuation during that hold. Compare late
restoration of the whole record, restoration before consumption, and preparation
of a distinct unbound slot. Cleanup subtracts only the failed contribution and
releases access if it is the last. Sixteen trials per policy run in separate
native Linux and stock-JIT KVM guests using shared payload storage.

**Result.** All **48 binding failures per guest return actual -E2BIG (-7)**.
All **16 late restorations per guest** change completed active zero back to
one. After copying changes the field layout, a second claim succeeds, updates
the marker through the old offset and subtracts pending zero to UINT64_MAX.
The earlier accepted entry also used the failed submission's increment, leaving
the counter two too high. All **32 controls per guest** preserve the accepted
sum, marker and count; their repeated claims refuse 125.

Native/JIT match **96 execution cases / 1,152 snapshots / 192 reports / 1,056
entries**, including the bad policy. All **48 stock loads admit**: 491 BPF
instructions, 2,567 JIT bytes and unchanged verifier budgets. First builds,
guests and extraction pass; timeouts and unexpected execution errors are zero.

**What it teaches.** A saved record includes mutable claim state. Copying it
back can undo another entry's completion without undoing its effects. Restoring
before consumption works in this finite schedule; separate preparation keeps
the accepted record untouched. General exclusion and rollback ownership remain
open.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential results](differential.csv), [admission](admission.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Compressed raw remains under
`results/proto-migration-access-payload-rollback-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-payload-rollback/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-payload-rollback/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

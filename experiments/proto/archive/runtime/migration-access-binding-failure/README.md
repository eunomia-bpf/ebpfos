# Payload preparation survives failed binding publication

**Question.** If writing a continuation payload succeeds but publishing its
binding fails, does removing the failed count contribution preserve work already
accepted through the old binding?

**Setup.** A capacity-one HASH holds key 0 → payload slot 1. That continuation
is accepted but has not run; an older continuation holds slot 0 on CPU 2.
CPU 1 reserves another contribution, writes a new payload, then attempts
BPF_NOEXIST insertion of key 1 into the full HASH. Compare leaving an overwritten
slot 1, restoring its previous payload after failure, and preparing distinct
slot 2. Cleanup always subtracts only the failed contribution. Sixteen trials
per policy execute in separate native Linux and stock-JIT KVM guests. Native
entries read shared C slots; compiled entries read actual ARRAY cells.

**Result.** All **48 binding attempts per guest fail with actual -E2BIG (-7)**.
Leaving the overwritten payload changes the accepted continuation's increment
and finishes **two above the accepted sum in all 16 trials per guest**.
Restoration and distinct-slot preparation preserve the sum in **all 32 controls
per guest**. Pending drains to zero, access releases once and the marker stays
intact under every policy. Native/JIT match **96 execution cases / 1,344 snapshots /
192 reports / 1,248 entries**, including the bad policy. All **48 stock loads
admit**: 473 BPF instructions, 2,462 JIT bytes and unchanged verifier budgets.
First builds, guests and extraction pass; timeouts and unexpected errors are zero.

**What it teaches.** A failed final publication does not undo an earlier payload
store. Count cleanup can be correct while accepted work changes. Restoration
works here before any entry consumes that slot; arbitrary concurrent rollback
is unmeasured. A distinct prepared slot leaves the current payload untouched.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential results](differential.csv), [admission](admission.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Compressed raw remains under
`results/proto-migration-access-binding-failure-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-binding-failure/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-binding-failure/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

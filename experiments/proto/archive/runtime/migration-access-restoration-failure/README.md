# Payload claim release after restoration fails

**Question.** If restoration of an owned payload really fails, can cleanup
release its claim and let accepted work continue without changing the increment?

**Setup.** CPU 2 claims the original continuation active 1→2, reserves pending
1→2 and writes prepared fields into its bound slot. Insertion into the full
binding HASH really fails. While it holds, a consumer refuses on active two.
Rollback then requests BPF_NOEXIST on the existing ARRAY slot, which really
fails -EEXIST. Compare ignoring that error and releasing the claim, retaining
the claim, and successful BPF_ANY restoration before release. Sixteen trials
per policy run the same C steps in separate native Linux and stock-JIT KVM guests.

**Result.** All **16 ignored failures per guest** let the accepted continuation
apply the prepared increment: counter **two too high**, despite zero pending
and one access release. All **16 checked failures per guest** keep the claim,
prevent that wrong update and leave accepted work blocked (pending one,
copy/read refusal). All **16 successful restores per guest** preserve the
accepted sum. Markers stay intact; no count underflows or repeated claims succeed.
Each guest records **32 actual -17 restorations / 48 actual -7 publications**.

Native/JIT match **96 cases / 1,248 snapshots / 192 reports / 1,152 entries**.
All **48 stock loads admit** (528 BPF instructions / 2,753 JIT bytes), budgets
unchanged. First builds, guests and extraction pass; timeouts, recursion misses
and unexpected execution/helper errors are zero.

**What it teaches.** Ownership release after failed rollback can expose the
failed preparation as accepted work. Refusing release avoids that effect here,
but leaves recovery unfinished. This measures a real map-flag refusal, not
allocation failure or a general ownership proof.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential](differential.csv), [admission](admission.csv), [maps](maps.csv),
[layouts](layouts.csv), and the
[existing lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Raw: `results/proto-migration-access-restoration-failure-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-restoration-failure/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-restoration-failure/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python orchestrates and extracts.
Canonical IR, BTF, libraries and images are reused in place.

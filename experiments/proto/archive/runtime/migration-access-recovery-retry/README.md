# Returning a failed recovery claim for retry

**Question.** If a recovery store really fails and its call returns, does
retaining the running phase preserve a usable retry path?

**Setup.** Failed publication and initial restoration leave one accepted
continuation claimed, with original fields retained in a journal. Recovery
claims active 2→3 and really fails BPF_NOEXIST restoration (-EEXIST). Compare
leaving active three with returning its claim 3→2, preserving both journal and
pending count. An ordinary consumer is tried before a second recovery uses
BPF_ANY. Sixteen trials per policy run the same C steps in separate native Linux
and stock-JIT KVM guests.

**Result.** All **16 retained running phases per guest** block the retry,
leaving accepted work pending, journal valid, and copy/read refusal. All
**16 returned claims per guest** still exclude the ordinary consumer, then
permit successful retry from original fields, accepted completion and layout
copying. Recovery never changes pending counts. Markers stay intact, no count
underflows or completed claims revive. Each guest records 32 actual -7
publications, 64 actual -17 stores and 16 successful retry restorations.

Native/JIT match **64 cases / 1,088 snapshots / 128 reports / 1,024 entries**.
All **32 stock loads admit** (623 BPF instructions / 3,323 JIT bytes), budgets
unchanged. First builds, guests and extraction pass; timeouts, recursion misses
and unexpected execution/helper errors are zero.

**What it teaches.** A returned failure must leave a state a later recovery
can acquire. Returning recovery ownership is separate from reopening ordinary
consumption: phase two permits retry while protecting prepared fields here.
This measures one failed store and one retry, not a general recovery protocol.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential](differential.csv), [admission](admission.csv), [maps](maps.csv),
[layouts](layouts.csv), and the
[existing lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Raw: `results/proto-migration-access-recovery-retry-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-recovery-retry/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-recovery-retry/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python orchestrates and extracts.
Canonical IR, BTF, libraries and images are reused in place.

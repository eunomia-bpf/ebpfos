# Retrying a pending-count reservation after completion

**Question.** After a count comparison loses to another producer, may a retry
compare-and-increment a newly read zero count, or must it refuse zero again?

**Setup.** A returned parent holds one group access reservation and publishes
key 0 in a capacity-three kernel HASH map. Admission closes. CPU 2 samples
pending one and holds before comparing 1→2; CPU 1 reserves 1→2 and really
publishes key 2. CPU 2 resumes, receives two and holds before one retry. In two
policies, both stored continuations complete, release access and allow copying
before that retry. The retry either accepts zero or refuses zero. A control
completes only key 2 before retrying, leaving key 0 protecting access. Sixteen
trials per policy run in separate native Linux and stock-JIT KVM guests.

**Result.** All **48 first comparisons per guest fail against two**. All
**16 retries accepting zero** later reserve 0→1 and publish key 1 after copying.
Its saved old counter offset updates the marker, losing its published counter
update. All **16 zero-refusing retries** return 125 without calling the map
helper. All **16 positive retries** reserve 1→2, publish key 1 and retain access
until both remaining continuations finish. Both controls preserve all accepted
updates. Every policy ends with zero pending, inactive records and balanced
reservation/release totals; those totals miss the escaped update.

The corrected native/JIT pair matches **96 trials / 1,632 snapshots / 192
reports / 1,344 entries**. All **48 stock loads admit**: 501 BPF instructions,
2,603 JIT bytes and two functions, with unchanged budgets. The first native
attempt completed its source cases but failed a controller entry-count check
(15 expected, 14 actual); no compiled guest ran in that attempt. Its evidence
is retained and checked against the corrected run. Corrected guests and first
extraction pass; timeouts, recursion misses and unexpected execution errors are zero.

**What it teaches.** An atomic retry does not authorize every value it can
successfully compare. It must reconsider whether the new count still permits
joining the protected group. One positive retry is measured; general retry
loops, group reuse and retirement remain open.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-reservation-retry-20261011-01/` and `-02/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-reservation-retry/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-reservation-retry/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

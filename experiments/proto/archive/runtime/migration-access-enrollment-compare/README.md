# Comparing the pending count when adding work

**Question.** If a producer observes positive pending work, may it increment
later without comparing that observation after the last completion runs?

**Setup.** A parent reserves access, increments a counter, publishes one
continuation and returns. Admission closes. CPU 2 observes ownership=1 and
pending=1, saves the descendant's field offset and holds before enrollment.
CPU 1 completes the last continuation and attempts copying. Three policies
increment after a separate nonzero check, compare-and-swap the observed count,
or complete enrollment by compare-and-swap before the first continuation runs.
Sixteen trials per policy run in separate native Linux and stock-JIT KVM guests.

**Result.** All **16 separate checks per guest** later increment pending
0→1 and publish a descendant after copying. That descendant increments the
marker through its saved counter offset and loses its accepted counter update.
All **16 comparisons against a changed count** reject with 11 and publish no
record, preserving every admitted update. All **16 comparisons against an
unchanged count** enroll successfully, retain access across the first completion
and preserve both updates after the descendant finishes.

Native/JIT match **96 trials / 1,248 snapshots / 192 reports / 1,056 entries**.
All **48 stock loads admit**: 364 BPF instructions, 1932 JIT bytes,
2 functions, unchanged verifier budgets. First builds, both guests and
first extraction pass; timeouts, recursion misses and unexpected errors are zero.

**What it teaches.** An earlier nonzero count does not authorize a later
increment. Comparing and incrementing in one atomic operation rejects this
completion race. Both successful and failed comparisons are measured; retries,
group reuse and general drain remain open.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-enrollment-compare-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-enrollment-compare/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-enrollment-compare/extract.py --run results/NEW-RUN
```

C is fixture input; C++ controls libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

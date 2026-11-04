# Replacing a record while its continuation is running

**Question.** Does replacing a HASH-map record stop a continuation that already
looked up and claimed the old record, so its count contribution can be removed?

**Setup.** A parent holds one access reservation, publishes key 0 and returns.
Admission closes. CPU 2 claims key 0 active 1→0 and holds before reading its
fields or updating the counter. CPU 1 reserves pending 1→2 and actually publishes
a successor using `BPF_ANY` at key 0. One policy removes the old contribution
2→1 on successful replacement; another keeps both. A distinct-key control
publishes the successor at key 1 and keeps both. The held entry returns, copying
is attempted, the successor runs and copying is attempted again. Sixteen trials
per policy execute in separate native Linux and stock-JIT KVM guests.

**Result.** All **32 same-key replacements per guest succeed**, yet every held
old entry finishes using its old record. All **16 contribution-removal cases**
release access when the old entry finishes and copy before the successor runs.
The successor then updates the marker instead of the migrated counter and
subtracts zero pending to UINT64_MAX. All **16 retained-count controls** finish
2→1→0 before copying and preserve both updates. All **16 distinct-key controls**
do likewise. Reservation/release totals balance even in the bad policy.

Native/JIT match **96 trials / 1,152 snapshots / 192 reports / 1,056 entries**.
All **48 stock loads admit**: 405 BPF instructions, 2,138 JIT bytes, two functions
and unchanged verifier budgets. First builds, guests and extraction pass;
timeouts, recursion misses and unexpected execution errors are zero.

**What it teaches.** Replacing the current key binding does not join an entry
already using the old record. Its remaining field access must still be covered.
Successful publication and an inactive current record do not establish that
old work has stopped. These finite controls do not prove arbitrary replacement,
map allocation lifetime, source workqueue drain or code retirement.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-running-replacement-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-running-replacement/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-running-replacement/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

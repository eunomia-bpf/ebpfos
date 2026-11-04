# Cancelling a transferred reservation

**Question.** May cancellation release a reservation transferred by a returned
parent when its continuation has already selected a field? Does marking the
continuation running before access prevent that release while still allowing
cancellation before start?

**Setup.** A parent reserves and increments a counter, saves the next increment
and field offset, and returns with its reservation transferred. CPU 2 starts
that continuation and pauses after selecting the counter address. CPU 1 closes
new admission, attempts cancellation and copying, then resumes CPU 2. Four
policies omit cancellation, leave the started continuation marked pending,
claim running before access, or cancel before starting it. Sixteen trials per
policy run in separate native Linux and stock-JIT KVM guests.

**Result.** Per guest, all **16 started-but-pending cancellations** release the
reservation and permit copying; the resumed continuation updates the marker
through its saved counter address. All **16 running claims** reject cancellation
and early copying, preserve both counter updates, and release before copying
succeeds. All **16 pre-start cancellations** suppress the continuation correctly.
All **48 independent late writers reject**.

Native and JIT match **128 trials / 1,536 snapshots / 256 actor reports**,
with 576 entries and 128 reservations/releases each. All **64 loads admit**:
339 BPF instructions, 1,781 JIT bytes, two functions and the unchanged
1,000,000 verifier work limit. First builds, both guests and first extraction
pass; timeouts, recursion misses and unexpected execution errors are zero.

**What it teaches.** A transferred reservation needs a clear owner while work
starts. A pending label cannot justify cancelling and releasing access after
the continuation has begun. Claiming running before selecting the field keeps
cancellation from removing its protection; cancelling while still pending
prevents the later entry from accessing that field. This finite protocol
fixture is not a compiled Linux workqueue or a general retirement proof.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-cancel-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-cancel/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-cancel/extract.py --run results/NEW-RUN
```

C is fixture input; C++ controls libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

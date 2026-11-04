# Nested access while migration closes new admission

**Question.** If an outer call already owns access when migration closes the
object to new callers, can its helper finish by using that access? What happens
if the helper instead tries to acquire a new reservation?

**Setup.** CPU 2 reserves access, updates the counter once and holds before a
direct helper call. CPU 1 closes admission while preserving the active count;
a fresh independent writer then tries to enter. The helper either acquires
independently or uses the field address covered by its outer call's reservation.
A third policy waits for outer return before closing; an unchanged cohort
supplies the actual two-update history. Migration copies only after outer
return and count drain. Sixteen trials per policy run in separate native and
stock-JIT KVM guests.

**Result.** Per final guest, all **16 nested reacquisitions after closure**
reject with 16 after the outer call's first update. The second update is lost,
the outer return is wrong, and later reads, final counter and sum differ from
the unchanged cohort. All **16 helpers using outer access** finish both updates,
and all **16 return-before-close controls** preserve every value and return.
All **48 independent late writers** reject; using the outer reservation does
not reopen admission to new calls.

The final native/JIT pair matches **128 trials, 1,408 shared snapshots and
256 actor reports**. Each guest executes 464 entries and 64 held outer calls,
with zero unexpected execution errors, recursion misses or diagnostic timeouts.
All **64 final loads admit**: 363 BPF instructions, 1,977 JIT bytes, four
functions, unchanged 1,000,000 verifier work limit. The first BPF load rejects
a compiler-produced pointer mask; separate helper entries admit. Both native
runs and first independent extraction succeed. The initial refusal is retained.

**What it teaches.** Closure must distinguish a new independent caller from
a helper continuing a call that already owns access. Using that outer access
protects the measured whole-call behavior while closure still excludes new
callers. This is one explicit nested-call control, not a general replacement
runtime or lifetime proof.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv),
[migration lesson](../../../../../archive/lessons/migration-claim-versus-ready.md) and
[pointer-mask lesson](../../../../../archive/lessons/masked-pointer-narrow-stack-spill.md).
Compressed raw remains in `results/proto-migration-nested-access-20261011-01/`
and `results/proto-migration-nested-access-20261011-02/`.

```sh
python3 experiments/proto/archive/runtime/migration-nested-access/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-nested-access/extract.py --run results/NEW-RUN \
  --failed-run results/proto-migration-nested-access-20261011-01
```

C supplies fixture bodies, C++ controls libbpf's C API, and Python builds,
runs and extracts. No product, image, kernel or verifier code changes;
canonical IR, BTF and images are reused in place.

# Enrolling a descendant before releasing shared access

**Question.** When the last pending continuation creates a descendant, must it
enroll that new work before releasing the group's access reservation?

**Setup.** A parent reserves access, increments a counter, publishes one
continuation and actually returns. Admission closes. That continuation creates
a descendant either before or after its completion releases access. Copying is
attempted between their executions. A third control finishes both before
copying. Sixteen trials per policy run in separate native Linux and stock-JIT
KVM guests, with actual returns between all entries.

**Result.** All **16 late enrollments per guest** allow copying while the new
descendant remains pending. Its saved counter offset then selects the marker:
its increment is missing from the counter, and its return is wrong. All **16
early enrollments** retain protection, reject copying with 16 and preserve both
updates after the descendant finishes. All **16 finish-before-copy controls**
also preserve results, despite enrolling after release. Final work counts are
zero and reservations/releases balance under every policy.

The final native/JIT pair matches **96 trials / 960 source entries**. All
**48 stock loads admit**: 267 BPF instructions, 1422 JIT bytes,
1 function, verifier budgets unchanged. Both runs and their extracts pass
with zero unexpected errors or recursion misses. The earlier complete pair is
also retained; its control name was corrected before repeating the schedule.

**What it teaches.** Newly created work must join the protected group before
its last reservation is released. Increasing pending work after release cannot
restore that protection. Correct final counts can hide an unsafe interval.
Concurrent enrollment and general workqueue/code retirement remain open.

[Analysis](analysis.md), [cases](cases.csv), [events](events.csv),
[summary](summary.csv), [attempts](attempts.csv), [admission](admission.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw evidence remains under
`results/proto-migration-access-descendant-20261011-01/` and
`results/proto-migration-access-descendant-20261011-02/`. CSVs retain both pairs.

```sh
python3 experiments/proto/archive/runtime/migration-access-descendant/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-descendant/extract.py --run results/NEW-RUN
# For the two retained attempts:
python3 experiments/proto/archive/runtime/migration-access-descendant/extract.py \
  --first results/proto-migration-access-descendant-20261011-01 \
  --run results/proto-migration-access-descendant-20261011-02
```

C is fixture input; C++ controls libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

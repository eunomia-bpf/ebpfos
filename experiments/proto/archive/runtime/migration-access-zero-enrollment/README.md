# Adding work after the last completion observes zero

**Question.** Between the last completion reducing pending work to zero and
releasing shared access, is the still-active reservation flag enough to admit
new work?

**Setup.** A parent takes one reservation, increments a counter, publishes one
continuation and returns. Admission closes. CPU 2 completes that continuation's
field update and decrements pending work, then holds before releasing access.
CPU 1 attempts enrollment while the flag is still active. Three policies check
only the flag, refuse to increase a zero pending count, or enroll before the
first completion starts. Sixteen trials per policy run in separate native
Linux and stock-JIT KVM guests.

**Result.** All **16 flag-only enrollments per guest** revive pending work
0→1, but the resumed completion still releases access. Copying succeeds while
the descendant remains pending; its saved counter offset then increments the
marker and loses its accepted counter update. All **16 nonzero-count checks**
reject enrollment with 125, publish no descendant and preserve every admitted
update. All **16 early-enrollment controls** preserve both updates and reject
copying until the descendant finishes. Every policy ends with zero pending
work and balanced reservations/releases.

Native/JIT match **96 trials / 1,248 snapshots / 192 reports / 1,056 entries**.
All **48 stock loads admit**: 357 BPF instructions, 1906 JIT bytes,
2 functions, unchanged verifier budgets. First builds, both guests and
first extraction pass; timeouts, recursion misses and unexpected errors are zero.

**What it teaches.** A still-held reservation can already have a completion
committed to releasing it. New work cannot revive a zero count by checking only
that flag. Refusing enrollment at zero preserves this measured boundary;
general concurrent enrollment and drain remain open.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-zero-enrollment-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-zero-enrollment/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-zero-enrollment/extract.py --run results/NEW-RUN
```

C is fixture input; C++ controls libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

# Enrollment across completed access-group reuse

**Question.** Can a producer's saved positive-count comparison enroll work in
a different group after the original group finishes and the count is reused?

**Setup.** A parent returns with one group access reservation and key 0 pending
in a capacity-two kernel HASH map. CPU 2 saves pending one, the old field offset
and its next increment, then holds before adding work. CPU 1 completes key 0,
releases access, copies the layout and starts a new parent/group at the same
state and map key. Pending is one again. Policies compare just the count or
compare the count with its saved group number in the same atomic word. A third
control uses that packed word but completes enrollment and joins the producer
before the old group finishes and is reused. Sixteen trials per policy run in
separate native Linux and stock-JIT KVM guests.

**Result.** All **16 count-only comparisons per guest** succeed against the new
one and really publish key 1 using the old offset. The new group's key 0 updates
the migrated counter correctly, but key 1 updates the marker and loses its
published counter update. All **16 count-and-group comparisons** expect 257
(group 1, count 1), receive 513 (group 2, count 1), return 11 and skip publication.
All **16 before-reuse controls** compare 257 successfully and complete both old
updates before copying. Both controls preserve accepted updates. Every trial
ends with zero pending and two balanced reservations/releases; no count underflow.

Native/JIT match **96 trials / 1,536 snapshots / 192 reports / 1,248 entries**.
All **48 stock loads admit**: 430 BPF instructions, 2,266 JIT bytes, two functions
and unchanged verifier budgets. First builds, guests and extraction pass;
timeouts, recursion misses and unexpected execution errors are zero.

**What it teaches.** Positive count equality does not associate a saved field
address with the current access group. Comparing the group and count together
rejects the measured stale enrollment and admits the matching group. The
before-reuse control retains the packed representation; no separate count-only
ordering control or general reuse/wrap proof is claimed.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-group-reuse-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-group-reuse/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-group-reuse/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

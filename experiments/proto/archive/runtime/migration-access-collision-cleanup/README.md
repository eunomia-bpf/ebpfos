# Deleting a pending record after refused insertion

**Question.** When insert-only publication fails because another producer owns
the pending key, may error cleanup delete that key?

**Setup.** A returned parent holds one access reservation and publishes key 0
in a capacity-three kernel HASH map. Admission closes. CPU 2 reserves pending
1→2 and holds before inserting key 1. CPU 1 reserves 2→3 and publishes at key 1,
or key 2 in the distinct-key control. CPU 2 resumes with actual insert-only
publication (`BPF_NOEXIST`). On refusal, cleanup either deletes the attempted
key and removes its own count contribution, or removes only its contribution.
Stored continuations then run with copying attempts between them. Sixteen trials
per policy execute in separate native Linux and stock-JIT KVM guests.

**Result.** All **16 bad cleanup cases per guest** encounter actual
-EEXIST=-17, then successfully delete the competitor's pending key. Own count
cleanup still correctly removes 3→2, but the deleted record's contribution
remains. Key 0 completes 2→1; both key 1 calls refuse 125 because the record is
absent. The accepted competitor update is missing; access remains held and
copying/final reading refuse 16. All **16 count-only controls** preserve that
record and complete 2→1→0 before copying. All **16 distinct-key controls** insert
successfully and complete all three continuations. No marker changes or count
underflows occur.

Native/JIT match **96 trials / 1,440 snapshots / 192 reports / 1,344 entries**.
All **48 stock loads admit**: 447 BPF instructions, 2,334 JIT bytes and two
functions at unchanged verifier budgets. First builds, guests and extraction
pass; timeouts, recursion misses and unexpected execution errors are zero.
Both guests report unstable TSC; this measures results and ordering, not timing.

**What it teaches.** A failed insertion gives no ownership of the occupied
record. Count cleanup and record deletion are separate responsibilities.
Removing the failed attempt's own contribution preserves accepted work in this
schedule; blindly deleting its attempted key loses another producer's work.
Concurrent completion, general key reuse and retirement remain open.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-collision-cleanup-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-collision-cleanup/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-collision-cleanup/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

# A delayed claim against a reused continuation

**Question.** After pending work is cancelled, can a delayed old entry claim
a reused continuation record and consume its new access reservation? Does
retaining an attempt number in that claim, or waiting for the old entry to
return before reuse, preserve the new work?

**Setup.** A parent increments a counter and transfers a reservation to a
continuation. CPU 2 saves its pending word, offset and increment, then pauses
before claiming running. CPU 1 closes admission, cancels the old work, releases
its reservation and copies the fields into the new layout. A second parent
increments the counter and reuses the continuation with a new reservation.
The old entry resumes, then a fresh entry attempts the new continuation.
Three policies reuse the same phase, include the attempt in the saved claim,
or join the old entry before reuse. Sixteen trials per policy run in separate
native Linux and stock-JIT KVM guests.

**Result.** All **16 phase-only claims per guest** succeed against new pending
work but use the old offset and increment: they update the marker and consume
the new reservation. All 16 fresh new continuations then reject as already done.
All **16 saved-attempt controls** reject the old entry with 125 and complete
the new update correctly. All **16 return-before-reuse controls** do likewise.
Reservation and release totals balance under every policy, including the failure.

Native/JIT match **96 trials / 1,248 snapshots / 192 actor reports**;
528 entries and 144 reservations/releases each. All **48 loads admit**:
371 BPF instructions, 1,870 JIT bytes, two functions, unchanged 1,000,000
verifier work limit. First builds, guests and extraction succeed; diagnostic
timeouts, recursion misses and unexpected execution errors are zero.

**What it teaches.** Owning the current pending phase does not associate an
old saved field address with the new reservation. A reused record can make
cancelled work look pending again. The measured attempt-number control retains
that association; joining the old entry avoids reuse while it can still claim.
These finite controls do not prove arbitrary reuse, attempt wrap or retirement.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed evidence remains under
`results/proto-migration-access-reuse-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-reuse/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-reuse/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.

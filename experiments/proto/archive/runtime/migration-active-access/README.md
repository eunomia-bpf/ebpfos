# A normal writer already active when migration claims busy

**Question.** Does atomically marking an object busy exclude a normal writer
that already checked the old layout but has not yet updated its field?

**Setup.** A counter and marker swap offsets in one live record. CPU 2 checks
the original version and holds before its atomic counter increment. CPU 1
claims busy, swaps fields and publishes ready while that writer remains active.
Controls either reserve the writer's access in the same atomic version word,
so the first migration claim fails, or finish the writer before claiming.
An unchanged cohort supplies the actual counter history. Sixteen trials per
policy execute in separate native and stock-JIT KVM guests.

**Result.** Per final guest, all **16 unreserved writers** use their old offset
after migration, increment the marker and return the wrong value. Following
reads, final counter, marker and sum differ from unchanged history. All **16
access reservations** prevent the first migration claim; retry after writer
return preserves every value. All **16 return-before-claim controls** also
preserve results and state.

Native and JIT match **128 final trials, 1,280 shared snapshots and 256 actor
reports**. Each guest executes 432 entries and 64 held writes, with zero
unexpected errors, recursion misses or diagnostic timeouts. All **64 final
stock loads admit**: 236 BPF instructions, 1,233 JIT bytes, unchanged
1,000,000 verifier work limit. The first attempt retains a complete native
run and a BPF load returning ENOSPC from a saturated 2 MiB diagnostic buffer.
A 16 MiB buffer admits identical BPF bytes; neither verifier budgets nor
source operations change.

**What it teaches.** Busy excludes callers that observe it; it does not revoke
an old layout selected by an active accessor. The access-reservation control
couples writer admission and migration ownership in one atomic word. It
serializes this one writer and adds reserve/release operations; it is not a
general access protocol or a zero-cost replacement runtime.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv),
[extended migration lesson](../../../../../archive/lessons/migration-claim-versus-ready.md)
and [log-capacity recurrence](../../../../../archive/lessons/px2-verifier-log-capacity.md).
Compressed raw remains under `results/proto-migration-active-access-20261011-01/`
and `results/proto-migration-active-access-20261011-02/`.

```sh
python3 experiments/proto/archive/runtime/migration-active-access/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-active-access/extract.py \
  --run results/NEW-RUN \
  --failed-run results/proto-migration-active-access-20261011-01
```

C supplies the fixture bodies, C++ controls libbpf's C API, and Python builds,
runs and extracts. No product, image, kernel or verifier code changes;
canonical IR, BTF and images are reused in place.

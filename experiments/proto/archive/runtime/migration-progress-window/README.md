# Publishing migration progress after changing a field

**Question.** Does checking saved progress prevent duplicate work when
re-entry occurs after a source field is overwritten but before that progress
is published?

**Setup.** CPU 2 claims a counter/marker record busy, saves its counter,
overwrites its original counter word, then holds inside the compiled prefix
before publishing phase 1. CPU 1 attempts re-entry while that invocation
is still active. Sixteen trials each compare a phase check after the store,
atomic phase reservation before copying, waiting for the original invocation
to return, and no migration. Stock `bpf_loop` implements the bounded
diagnostic hold; release is another invocation of the same admitted TC
program. A separate native Linux KVM guest executes the C field operations
with atomic accesses and a native bounded hold.

**Result.** All 16 after-store reentries per guest see phase 0 and overwrite
the saved counter with the marker. Following reads, writes and final state
are wrong. All 16 reservation controls and 16 return-first controls skip
duplicate copying and preserve unchanged results and state. The successful
native/JIT pair matches 128 trials and 1,408 state rows: 496 source entries,
128 writes, 128 reads, 96 prefix attempts and 48 held prefixes per guest.
All 64 corrected loads admit; timeouts, unexpected execution errors and
recursion misses are zero.

**What it teaches.** Publishing completed progress after a store leaves an
interval in which another invocation can repeat that store. Re-entry must
also respect an invocation whose work is still in progress. Reservation
protects this interval; recovery if its owner never finishes remains open.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [maps](maps.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[extended lesson](../../../../../archive/lessons/migration-continuation-replay.md).
Successful raw: `results/proto-migration-progress-window-20261011-02/`.
Earlier raw: `results/proto-migration-progress-window-20261011-01/` contains
a completed native run and one stock rejection: the hold passed a map
pointer where `bpf_loop` requires a stack context. The corrected context
contains the same map pointer in a stack record. Both attempts are retained,
compressed and untracked. CSVs include that earlier native run and rejection.

```sh
python3 experiments/proto/archive/runtime/migration-progress-window/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-progress-window/extract.py --run results/NEW-RUN
```

The published extract also uses
`--rejected-run results/proto-migration-progress-window-20261011-01`.
C is fixture input, C++ controls libbpf's C API, and Python builds, runs and
extracts. This is explicit migration/continuation code, not a compiler pass
or generated migration. No product, image, kernel or verifier changes are
made; canonical IR, BTF and images are not copied.

# Publishing a continuation while its parent still uses the field

**Question.** Can a published continuation finish and release transferred
access while its parent still has one field write left to perform?

**Setup.** A parent reserves access, saves the counter address and initializes
a continuation. CPU 2 holds that parent before its write. CPU 1 tries the
continuation, closes admission and attempts to exchange the counter and marker
fields. Three policies publish the continuation before the hold, publish after
the parent's last write, or finish the parent before closure. Sixteen trials
per policy run in separate native Linux and stock-JIT KVM guests.

**Result.** All **16 early publications per guest** let the continuation finish
and release access while the parent remains held. Copying then succeeds; the
resumed parent writes into the marker at its saved address, omitting its
increment from the counter and returning the wrong value. All **16 later
publications** reject the first continuation and copying attempts, retain
protection until the parent writes, then complete and copy correctly. The
**16 finish-first controls** also preserve results and fields.

Native/JIT match **96 trials, 1,152 state rows and 192 actor reports**:
480 source entries per guest. All **48 loads admit** (313 BPF
instructions, 1598 JIT bytes, 2 functions) with the
unchanged verifier budget. First builds and native guest pass; the first compiled archive is incomplete.
The compiled retry and first extraction pass; unexpected
errors, hold timeouts and recursion misses are zero.

**What it teaches.** Transferring a reservation cannot make it releasable while
the parent still uses the protected address. A visible pending record can
finish before its publisher. Waiting to publish until the last field access
protects this measured window; it supplies no general workqueue or retirement
protocol.

[Analysis](analysis.md), [cases](cases.csv), [states](stages.csv),
[actor reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed evidence remains under
`results/proto-migration-access-ready-20261011-01/` (first native and incomplete
compiled export) and `results/proto-migration-access-ready-20261011-02/`
(compiled retry).

```sh
python3 experiments/proto/archive/runtime/migration-access-ready/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-ready/extract.py --run results/NEW-RUN
```

C is fixture input, C++ controls libbpf's C API, and Python builds, transports
and extracts. Canonical IR, BTF, libraries and images are reused in place.

The saved pair extracts with `--run results/proto-migration-access-ready-20261011-02`
`--native-run results/proto-migration-access-ready-20261011-01`
`--incomplete-run results/proto-migration-access-ready-20261011-01`.

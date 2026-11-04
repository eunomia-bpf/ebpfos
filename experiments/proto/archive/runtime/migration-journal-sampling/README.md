# Reading undo data and its migration attempt across reuse

**Question.** If an undo reads its saved counter and attempt number on opposite
sides of journal reuse, can claiming that sampled attempt still restore the
wrong counter? Does reversing those reads reject the mixed observation?

**Setup.** One journal word packs the attempt number and four-bit phase.
CPU 2 holds between reading that word and the saved validity/counter. CPU 1
recovers the first migration, completes normal access and runs a second
failing migration on the same object. Both read orders retain their sampled
word for the final compare-and-exchange. A return-before-reuse control and an
original-access cohort supply references. Sixteen trials per policy run in
separate native and stock-JIT KVM guests, with atomic shared words and stock
`bpf_loop` for the diagnostic hold.

**Result.** Per guest, all **16 data-first samples** retain the first counter
but read and claim the second attempt, losing the intervening normal update.
All **16 attempt-first samples** retain the first attempt but read the second
counter; their atomic claims reject with ECANCELED=125 and change no object
or journal field. Fresh recovery restores the second counter. All **16
return-before-reuse controls** also preserve original-access results and state.

Native and JIT match **128 trials, 1,536 shared snapshots and 256 actor reports**.
Each guest executes 640 entries and 48 held undos. All **64 stock loads admit**: 333 BPF instructions, 1,860 JIT bytes,
unchanged 1,000,000 verifier work limit.
Builds, both guests and first extraction succeed; diagnostic timeouts,
unexpected execution errors and recursion misses are zero.

**What it teaches.** An atomic ownership claim can succeed with recovery data
read before that ownership word. Reading the word first and retaining it for
the final claim rejects the demonstrated mixture after reuse. This does not
make the separate field reads a snapshot or establish general recovery,
attempt wrap, owner death or code retirement.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv) and
[extended recovery lesson](../../../../../archive/lessons/migration-undo-value-validity.md).
Raw: `results/proto-migration-journal-sampling-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-journal-sampling/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-journal-sampling/extract.py --run results/NEW-RUN
```

# Reusing a journal while an old undo still clears it

**Question.** Can recovery reopen original-layout access after restoring the
counter but before its final journal-validity clear, if another migration
reuses that journal before the old recovery returns?

**Setup.** CPU 2 runs a failing migration, restores its saved counter through
exclusive undo, then holds after reopening access. One policy leaves the
validity clear pending; a control clears it before reopening. CPU 1 completes
a normal read/write and runs a second failing migration using the same journal.
Release resumes the old undo, then CPU 1 attempts the second recovery. A third
control waits for the first undo to return before reuse; an original-access
cohort supplies the reference. Sixteen trials per policy execute in separate
native and stock-JIT KVM guests, with atomic shared words and stock `bpf_loop`
for the diagnostic hold.

**Result.** Per guest, all **16 early reopenings** let the old undo clear the
second migration's new validity flag. Its saved counter remains present,
but recovery skips restoration; final reads return the marker. Both undos
return the previous busy tag successfully, and the final tag and phase clear.
All **16 cleanup-before-reopening controls** and **16 return-before-reuse
controls** preserve original-access results and final state.

Native and JIT match **128 trials, 1,536 shared snapshots and 256 actor reports**.
Each guest executes 592 entries and 48 held first undos. All **64 stock loads
admit**: 280 BPF instructions, 1,544 JIT bytes, unchanged 1,000,000 verifier
work limit. Builds, both guests and first extraction succeed; diagnostic
timeouts, unexpected execution errors and recursion misses are zero.

**What it teaches.** Restoring the object does not finish recovery if an old
call can still write a journal that the next migration may reuse. The recovery
boundary includes the remaining journal writes. This measures two ordered
migrations on one object, not general epoch reuse or owner-death recovery.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv) and [extended recovery lesson](../../../../../archive/lessons/migration-undo-value-validity.md).
Raw: `results/proto-migration-journal-reuse-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-journal-reuse/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-journal-reuse/extract.py --run results/NEW-RUN
```

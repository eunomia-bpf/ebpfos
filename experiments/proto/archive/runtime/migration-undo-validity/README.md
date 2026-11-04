# Undo after a reserved migration returns an error

**Question.** Does the copying phase alone establish that a saved counter is
usable for undo when a migration returns an error?

**Setup.** A small C field-migration fixture compiled both to native code and
eBPF, executed in separate four-CPU KVM Linux guests. CPU 2 claims a busy tag,
reserves copying=3, then returns injected EIO=5 before saving the counter,
after saving it, or after replacing its source word with the marker. The
caller waits for that return before recovery. CPU 1 reads before and after
recovery; a following CPU-2 write and final read observe the recovered state.
The journal starts at zero. Unconditional undo is compared with undo that
uses a saved-value validity flag, and with an actual unchanged-history run.
Seven policies, sixteen trials each; no concurrent writer during recovery.

**Result.** Per guest, all 16 unconditional undos before the save replaced
the untouched counter with zero. Subsequent reads and writes were wrong.
The 48 validity-checked recoveries preserved the unchanged results and final
state at all three failure points; they skipped 16 unwritten journal entries.
Unconditional undo after saving also preserved all 32 trials. All 96 busy
reads deferred, and all 96 deliberately failed prefixes returned 5.

The separate native/JIT runs matched **224 trials, 2,016 shared snapshots and
4,032 actor reports**. Each executed 848 source entries: 224 writes, 336
reads, 96 claims, 96 failing prefixes and 96 aborts. All **112 stock loads
admitted**: 169 loaded BPF instructions, 851 JIT bytes, 187 processed verifier
instructions, unchanged 1,000,000 work limit. Unexpected errors and recursion
misses were zero. [Results](summary.csv), [cases](cases.csv),
[shared states](stages.csv), [admission](admission.csv), [analysis](analysis.md).

**What it teaches.** Ownership of an unfinished migration does not establish
which undo values exist. A returning failure can precede the save itself.
Recovery must preserve that distinction before reopening old-layout access.
This tests explicit returning errors at three source boundaries, not a lost
CPU, a dead owner, concurrent recovery or an automatically generated migrator.
The [lesson](../../../../../archive/lessons/migration-undo-value-validity.md) records
the new undo-before-save trap.

Raw: `results/proto-migration-undo-validity-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-undo-validity/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-undo-validity/extract.py --run results/NEW-RUN
```

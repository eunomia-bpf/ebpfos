# Cancellation between a generation check and a field store

**Question.** Does checking the current cancellation generation inside a
running migrator prevent a later store after abort has reopened old-layout access?

**Setup.** CPU 2 claims busy, reserves copying=3, saves the old counter and
captures generation 1. It compares the current generation before its next
layout store. A diagnostic hold is placed either before that comparison or
after the matching branch has passed. While it holds, CPU 1 aborts, advances
generation to 2, restores the counter, reopens access, and completes a read
and normal write. Release resumes the migrator. A return-first control delays
undo until that invocation finishes; an unchanged cohort supplies the reference.
Sixteen trials per policy run in separate native and stock-JIT KVM guests.
Shared words are atomic; stock `bpf_loop` implements the compiled hold.

**Result.** Per guest, all **16 checks before the hold** match generation 1,
yet the resumed store overwrites the completed normal update after generation
has become 2. Final reads return the marker. All **16 checks after the hold**
observe generation 2, return ECANCELED=125 and skip the store. All **16
return-first controls** also preserve unchanged results and final state.

Native and JIT match **128 trials, 1,280 shared snapshots and 256 actor reports**.
Each guest executes 448 entries, including 128 writes, 128 reads and 48 held
prefixes. All **64 stock loads admit**: 321 BPF instructions, 1,867 JIT bytes,
unchanged 1,000,000 verifier work limit. Timeouts, unexpected execution errors
and recursion misses are zero. Builds, guests and the first extraction succeed.

**What it teaches.** An atomic generation read and a later field store remain
separate operations. The check detects cancellation that precedes the check;
it does not exclude cancellation between that check and the store. The ordered
after-hold control proves that detection works at this boundary, not a general
cancellation protocol. Coupling store ownership with abort remains open.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv) and [extended recovery lesson](../../../../../archive/lessons/migration-undo-value-validity.md).
Raw: `results/proto-migration-cancel-check-window-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-cancel-check-window/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-cancel-check-window/extract.py --run results/NEW-RUN
```

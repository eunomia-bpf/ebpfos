# Binding an undo claim to its saved migration attempt

**Question.** Can a delayed undo claim the current recovery phase and apply a
counter saved from an earlier migration after the same journal is reused?

**Setup.** One ownership word packs an attempt number above a four-bit phase.
CPU 2 saves the first undo inputs and holds before claiming recovery. CPU 1
recovers that migration, completes a normal read/write and runs a second
failing migration on the same object. The delayed undo either compares the
current ownership word or the word associated with its saved inputs. A third
control returns before reuse; an original-access cohort supplies the reference.
Sixteen trials per policy execute in separate native and stock-JIT KVM guests,
with atomic shared words and stock `bpf_loop` for the hold.

**Result.** Per guest, all **16 current-phase claims** reserve the second
attempt but restore the first attempt's counter, losing the intervening
update. All **16 saved-attempt claims** fail the compare-and-exchange and
return ECANCELED=125 without changing the new journal or object. Its fresh
recovery restores the updated counter. All **16 return-before-reuse controls**
also preserve original-access results and final state.

Native and JIT match **128 trials, 1,536 shared snapshots and 256 actor reports**.
Each guest executes 640 entries and 48 held undos. All **64 stock loads admit**:
318 BPF instructions, 1,781 JIT bytes, unchanged 1,000,000 verifier work limit.
Builds, both guests and first extraction succeed; diagnostic timeouts,
unexpected execution errors and recursion misses are zero.

**What it teaches.** Exclusive ownership of the current recovery does not
associate previously saved inputs with that recovery. The atomic claim must
retain that association, or the inputs must be obtained under suitable current
ownership. The measured saved-attempt control covers this ordered reuse, not
general concurrent journal snapshots, attempt wrap or owner-death recovery.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv) and [extended recovery lesson](../../../../../archive/lessons/migration-undo-value-validity.md).
Raw: `results/proto-migration-undo-attempt-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-undo-attempt/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-undo-attempt/extract.py --run results/NEW-RUN
```

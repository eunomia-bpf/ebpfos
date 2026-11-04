# Aborting a migration while its owner is still running

**Question.** Does undo with a valid saved counter safely reopen old-layout
access while the reserved migrator remains active?

**Setup.** CPU 2 reserves copying=3, saves the old counter and marks it valid,
then holds before overwriting the source field. CPU 1 either undoes and reopens
access immediately, or releases and joins the migrator before undo. A read
and following write use the reopened original layout. Releasing the held
migrator lets it overwrite the field and return injected EIO=5. Sixteen trials
per policy, plus unchanged controls, run in separate native and stock-JIT
four-CPU KVM Linux guests. All shared words use atomic accesses. The hold uses
stock `bpf_loop` with a stack context; release is compiled code.

**Result.** Per guest, all **16 early undos** restore a valid counter and clear
the reservation, but the still-active migrator later overwrites a completed
normal write. Final reads return the marker instead of the counter. All
**16 return-first controls** preserve the unchanged results and state.
The early policy's normal write returns, sum and call count still match the
unchanged history, so those observations alone miss the lost field update.

Native and JIT match **96 trials, 960 shared snapshots and 192 actor reports**.
Each guest executes 320 entries: 96 writes, 96 reads, 32 claims, 32 failing
prefixes, 32 valid undos and 32 releases. All **48 stock loads admit**:
252 BPF instructions, 1,485 JIT bytes, unchanged 1,000,000 verifier work limit.
There are 32 held prefixes per guest and zero timeouts, unexpected execution
errors or recursion misses. One host extraction error was corrected and
retained; guest execution did not change.

**What it teaches.** Clearing migration state does not stop the code that
already owns the work. Recovery must account for that invocation's remaining
writes before reopening access. This ordered return-first control does not
establish recovery after owner death or a general cancellation mechanism.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv) and [extended recovery lesson](../../../../../archive/lessons/migration-undo-value-validity.md).
Raw: `results/proto-migration-abort-active-owner-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-abort-active-owner/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-abort-active-owner/extract.py --run results/NEW-RUN
```
